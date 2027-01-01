# -*- coding: utf-8 -*-
"""Apre il video dentro il ponte, con le funzioni di Stream4Me, senza riavviare Stream4Me.

Prima il ponte passava a Stream4Me l'elemento scelto: Kodi doveva avviare un altro processo
Python, ricaricare tutto Stream4Me, riprodurre un video finto per chiudere la richiesta e poi
quello vero (6-8 secondi su una TV lenta). Qui:
  prepare()  trova i server della fonte e l'indirizzo del video. Si puo' chiamare in
             anticipo, mentre l'utente sta ancora scegliendo;
  play()     consegna il video a Kodi. A costruire l'elemento (intestazioni, inputstream,
             sottotitoli) e' platformtools.play_video di Stream4Me: il ponte sostituisce solo
             l'ultimo passo (set_player) e la domanda sulla qualita' quando ce n'e' una sola.
Restano di Stream4Me anche "riprendi da..." e il segno di visto.
Se qualcosa di Stream4Me e' cambiato e questa strada fallisce, hand_over() usa quella di prima.
"""
import json
import sys
import threading

import xbmc
import xbmcgui
import xbmcplugin

import comune
import qualita
import veloce
from comune import log, log_error

# i moduli dei server tengono dati in variabili globali: una preparazione alla volta
_lock = threading.Lock()


class NotPlayable(Exception):
    """La fonte non ha un video funzionante; il messaggio e' per l'utente."""


class Ready(object):
    """Un video pronto, o un elenco di server da cui scegliere."""

    def __init__(self, item=None, parent=None, servers=None):
        self.item, self.parent, self.servers = item, parent, servers


def tag(item, wanted):
    """Dati del titolo cercato sull'elemento da riprodurre.

    I siti spesso non sanno stagione ed episodio (es. "Steel Ball Run Ep. 1"): senza,
    Kodi non li conosce e il servizio Trakt non riesce a registrare la visione.
    """
    info = item.infoLabels
    info['tmdb_id'] = wanted.tmdb_id
    if wanted.year:
        info['year'] = wanted.year
    if wanted.kind == 'movie':
        info['mediatype'] = 'movie'
        info['title'] = wanted.title
        item.contentType = 'movie'
        return
    info['mediatype'] = 'episode'
    info['tvshowtitle'] = wanted.title
    info['season'] = wanted.season
    info['episode'] = wanted.episode
    info['title'] = wanted.episode_title or 'Episodio %s' % wanted.episode
    item.contentType = 'episode'
    item.contentSerieName = wanted.title
    item.contentSeason, item.contentEpisodeNumber = wanted.season, wanted.episode


# ---------------------------------------------------------------- preparazione

def prepare(source_item, wanted, server=None):
    """Ready per la fonte scelta. Con piu' server prova quello usato l'ultima volta (server)."""
    from platformcode import platformtools
    with _lock:
        item = source_item.clone()
        if wanted is not None:
            tag(item, wanted)
        channel = platformtools.channelImport(item.channel)
        if item.action == 'play':
            servers = [item]
        else:
            servers = [s for s in getattr(channel, item.action)(item) or [] if s.server]
        if not servers:
            raise NotPlayable('Nessun video su questa fonte')
        if len(servers) > 1:
            known = [s for s in servers if server and server_name(s) == server]
            if not known:
                return Ready(parent=item, servers=servers)
            servers = known
        return Ready(item=_resolve(channel, servers[0]), parent=item)


def prepare_server(ready, position):
    """Come prepare(), per il server scelto a mano dall'elenco."""
    from platformcode import platformtools
    with _lock:
        item = ready.servers[position]
        return Ready(item=_resolve(platformtools.channelImport(item.channel), item), parent=ready.parent)


def server_name(item):
    return item.serverName or item.title or item.server


def _resolve(channel, item):
    """Indirizzo del video: gli stessi passi di launcher.play e platformtools.play_video."""
    from core import httptools, servertools
    item = item.clone(no_return=True)
    name = server_name(item)
    if item.referer:
        httptools.default_headers['Referer'] = item.referer
    if hasattr(channel, 'play'):
        answer = channel.play(item) or []
        if answer and isinstance(answer[0], list):
            item.video_urls = answer
        elif answer:
            item = answer[0]
        else:
            raise NotPlayable('Il video non e\' disponibile')
    item.server = (item.server or 'directo').lower()
    if item.server == 'torrent':
        raise NotPlayable('Le fonti torrent non sono supportate')
    if not item.video_urls:
        with veloce.pages_once():
            urls, ok, message = servertools.resolve_video_urls_for_playing(
                item.server, item.url, item.password, False)
        if not ok or not urls:
            raise NotPlayable((message or 'Il video non e\' disponibile').replace('<br/>', ' '))
        item.video_urls = urls
    item.bridge_server = name
    return item


# ---------------------------------------------------------------- riproduzione

def play(ready, handle=-1, before=None):
    """Avvia il video. handle >= 0: Kodi aspetta la risposta a una richiesta di riproduzione.

    before: funzione da chiamare un attimo prima dell'avvio (la scheda della serie si chiude).
    Ritorna False se l'utente ha chiuso una delle domande di Stream4Me (qualita', riprendi).
    """
    from platformcode import config, platformtools
    item = ready.item
    state = {'delivered': False}

    original_player, original_choice = platformtools.set_player, platformtools.get_seleccion

    def choose_quality(default_action, options, selected, video_urls):
        if len(video_urls) == 1:
            return 0
        position = qualita.pick([platformtools.calcResolution(v[0]) % 10000 for v in video_urls])
        if position is not None:
            return position
        return original_choice(default_action, options, selected, video_urls)

    def set_player(it, listitem, mediaurl, view, strm):
        state['delivered'] = True
        if before:
            before()
        qualita.apply(listitem)
        if config.get_setting('player_mode') not in (0, 1) or not mediaurl:
            return original_player(it, listitem, mediaurl, view, strm)
        deliver(platformtools, it, listitem, mediaurl, handle)

    platformtools.set_player, platformtools.get_seleccion = set_player, choose_quality
    try:
        _trakt(item)
        _forget_server_list()
        platformtools.play_video(item)
    finally:
        platformtools.set_player, platformtools.get_seleccion = original_player, original_choice
    log('play: delivered=%s server=%s "%s"' % (state['delivered'], item.server, item.video_urls[0][0]))
    return state['delivered']


def deliver(platformtools, item, listitem, mediaurl, handle):
    """Consegna il video a Kodi: come risposta alla sua richiesta, o avviando il lettore."""
    from platformcode import config, xbmc_videolibrary
    item.options = {'strm': False}
    describe(listitem, item.infoLabels)
    if item.subtitle:
        listitem.setSubtitles(item.subtitle if isinstance(item.subtitle, list) else [item.subtitle])
    start = 0
    if config.get_setting('player_mode') == 1 and not (handle >= 0 and kodi_asked_resume()):
        # mentre Kodi aspetta la risposta la sua rotellina copre la domanda "riprendi da..."
        xbmc.executebuiltin('Dialog.Close(busydialog,true)')
        start = platformtools.resume_playback(platformtools.get_played_time(item))
    listitem.setPath(mediaurl)
    if listitem.getProperty('inputstream'):
        listitem.setContentLookup(False)      # il tipo e' gia' noto: Kodi non deve chiedere al sito
    if handle >= 0:
        if start:
            listitem.getVideoInfoTag().setResumePoint(start, start + 3600)
        xbmcplugin.setResolvedUrl(handle, True, listitem)
    else:
        if start:
            listitem.setProperty('StartOffset', str(start))
        # dalla coda, e non da solo: cosi' il tasto "successivo" funziona (prossimo.py)
        playlist = xbmc.PlayList(xbmc.PLAYLIST_VIDEO)
        playlist.clear()
        playlist.add(mediaurl, listitem)
        xbmc.Player().play(playlist, startpos=0)
    wait_playing(20)
    if not mediaurl.startswith('plugin'):
        xbmc_videolibrary.mark_auto_as_watched(item)


def kodi_asked_resume():
    """True se Kodi ha gia' chiesto "Riprendi da... / Dall'inizio", e quindi si ricorda da solo
    da dove ripartire. Lo chiede quando ha un segnalibro per l'indirizzo che gli si e' aperto."""
    try:
        answer = json.loads(xbmc.executeJSONRPC(json.dumps({
            'jsonrpc': '2.0', 'id': 1, 'method': 'Files.GetFileDetails',
            'params': {'file': sys.argv[0] + sys.argv[2], 'media': 'video', 'properties': ['resume']}})))
        return answer['result']['filedetails']['resume']['position'] > 0
    except (KeyError, TypeError, ValueError):
        return False


def describe(listitem, info):
    """Titolo, stagione ed episodio per Kodi e per Trakt.

    Li scrive gia' Stream4Me, ma tutti insieme: se un solo valore non e' valido si perdono tutti.
    """
    kind = info.get('mediatype')
    if kind not in ('movie', 'episode') or not info.get('title'):
        return
    tag = listitem.getVideoInfoTag()
    tag.setMediaType(kind)
    tag.setTitle(info['title'])
    listitem.setLabel(info['title'])
    if str(info.get('year') or '').isdigit():
        tag.setYear(int(info['year']))
    if kind == 'movie':
        if info.get('tmdb_id'):
            tag.setUniqueIDs({'tmdb': str(info['tmdb_id'])}, 'tmdb')
    elif info.get('tvshowtitle') and info.get('season') is not None and info.get('episode'):
        tag.setTvShowTitle(info['tvshowtitle'])
        tag.setSeason(int(info['season']))
        tag.setEpisode(int(info['episode']))


def wait_playing(seconds):
    player, monitor = xbmc.Player(), xbmc.Monitor()
    for _ in range(seconds * 5):
        if player.isPlayingVideo():
            return True
        if monitor.waitForAbort(0.2):
            break
    return False


def _trakt(item):
    """Dice al servizio Trakt quale titolo e'. Stream4Me aggiunge un nome ("slug") ricavato dal
    titolo dell'episodio, che su Trakt puo' essere quello di un'altra serie: basta l'ID di TMDB."""
    tmdb_id = str(item.infoLabels.get('tmdb_id') or '')
    if tmdb_id.isdigit():
        xbmcgui.Window(10000).setProperty('script.trakt.ids', json.dumps({'tmdb': int(tmdb_id)}))
        return
    try:
        from core import trakt_tools
        trakt_tools.set_trakt_info(item)
    except Exception:
        pass


def _forget_server_list():
    """A fine video Stream4Me riapre l'ultimo elenco di server: qui non serve."""
    try:
        from core import db
        db['player']['itemlist'] = []
        db.close()
    except Exception:
        log_error('db')


def refuse(handle):
    if handle >= 0:
        xbmcplugin.setResolvedUrl(handle, False, xbmcgui.ListItem())


# ---------------------------------------------------------------- strada di riserva

def hand_over(source_item, wanted, handle=-1):
    """Passa l'elemento a Stream4Me, che lo apre da solo (piu' lento, ma e' il suo modo normale)."""
    item = source_item.clone(action='play_from_library', next_action=source_item.action)
    tag(item, wanted)
    url = comune.S4ME + '?' + item.tourl()
    log('handing over to S4Me: channel=%s action=%s' % (item.channel, source_item.action))
    if handle >= 0:
        xbmcplugin.setResolvedUrl(handle, True, xbmcgui.ListItem(path=url))
    else:
        xbmc.executebuiltin('PlayMedia(%s)' % url)


