# -*- coding: utf-8 -*-
"""S4Me Ponte: collega TMDb Helper (o qualsiasi catalogo con ID TMDB) a Stream4Me.

URL accettati:
  plugin://plugin.video.s4me.bridge/?type=movie&tmdb=<id>[&title=..&year=..]
  plugin://plugin.video.s4me.bridge/?type=episode&tmdb=<id serie>&season=<n>&episode=<n>[&title=..&year=..]
  plugin://plugin.video.s4me.bridge/?mode=lista&item=<parte dopo "?" di un URL S4Me>   (widget leggeri)
  plugin://plugin.video.s4me.bridge/?mode=setup    "Configura tutto" (vedi setup.py)
  plugin://plugin.video.s4me.bridge/?mode=trakt    collega Trakt
  plugin://plugin.video.s4me.bridge/               menu dell'addon
  aggiungendo &debug=1 a film/episodio la ricerca gira senza finestra e scrive i risultati in kodi.log

Flusso di film ed episodi:
  1. legge da TMDB titoli e nomi delle stagioni (poche richieste, fonti.Target);
  2. cerca su tutti i siti abilitati nella ricerca globale di S4Me, in parallelo;
  3. ogni sito che ha il titolo compare subito nella finestra (finestra.choose_source),
     per le serie gia' con l'episodio giusto: si sceglie solo sito e lingua;
  4. passa a Stream4Me un elemento "play_from_library": S4Me apre la sua finestra
     dei server e riproduce. Stream4Me non viene modificato.
"""
import os
import re
import sys
import time
from urllib.parse import parse_qsl, quote_plus

import xbmc
import xbmcaddon
import xbmcgui
import xbmcplugin
import xbmcvfs

S4ME_ID = 'plugin.video.s4me'
HANDLE = int(sys.argv[1]) if len(sys.argv) > 1 and sys.argv[1].lstrip('-').isdigit() else -1
PARAMS = dict(parse_qsl(sys.argv[2][1:])) if len(sys.argv) > 2 else {}
HEADING = 'Stream4Me'


def log(msg):
    xbmc.log('[s4me.bridge] %s' % msg, xbmc.LOGINFO)


def notify(msg):
    xbmcgui.Dialog().notification(HEADING, msg, xbmcgui.NOTIFICATION_INFO, 5000)


def cancel_resolve():
    if HANDLE >= 0:
        xbmcplugin.setResolvedUrl(HANDLE, False, xbmcgui.ListItem())


def load_s4me():
    """Rende importabili i moduli di Stream4Me, come fa il suo default.py."""
    xbmc.translatePath = xbmcvfs.translatePath
    xbmc.validatePath = xbmcvfs.validatePath
    xbmc.makeLegalFilename = xbmcvfs.makeLegalFilename
    path = xbmcvfs.translatePath(xbmcaddon.Addon(S4ME_ID).getAddonInfo('path'))
    sys.path.insert(0, path)
    from platformcode import config
    sys.path.insert(0, xbmcvfs.translatePath(os.path.join(config.get_runtime_path(), 'lib')))
    os.environ['TMPDIR'] = config.get_temp_file('')


_CHANNEL_INFO = {}


def channel_info(channel):
    """(nome, logo) del sito."""
    if channel not in _CHANNEL_INFO:
        from core import channeltools
        try:
            params = channeltools.get_channel_parameters(channel) or {}
        except Exception:
            params = {}
        _CHANNEL_INFO[channel] = (params.get('title') or channel, params.get('thumbnail') or '')
    return _CHANNEL_INFO[channel]


def choose(items, heading, entry_fn, preselect=-1):
    """Una sola voce: la prende. Piu' voci: finestra di scelta con icone."""
    if len(items) == 1:
        return items[0]
    listitems = []
    for it in items:
        label, label2, thumb = entry_fn(it)
        li = xbmcgui.ListItem(label, label2)
        li.setArt({'icon': thumb or '', 'thumb': thumb or ''})
        listitems.append(li)
    idx = xbmcgui.Dialog().select(heading, listitems, useDetails=True, preselect=preselect)
    return items[idx] if idx >= 0 else None


def open_manual_search(mode, title):
    """Ripiego: apre la normale ricerca di S4Me per scegliere a mano."""
    url = 'plugin://%s/?channel=search&action=new_search&mode=%s&search_text=%s' % (S4ME_ID, mode, quote_plus(title))
    xbmc.executebuiltin('ActivateWindow(Videos,"%s",return)' % url)


def pick_by_hand(source, target):
    """La fonte non ha l'episodio pronto: elenco episodi del sito, con quello cercato preselezionato."""
    import fonti
    from platformcode import platformtools
    module = platformtools.channelImport(source.channel)
    eps = fonti.list_episodes(module, source.item, target.season)
    if not eps:
        return None
    wanted = target.episode if target.kind == 'tv' else None
    guess = next((i for i, it in enumerate(eps) if fonti.ep_number(it) == wanted), -1)
    heading = ('S%02dE%02d: scegli l\'episodio' % (target.season or 0, target.episode or 0)
               if target.kind == 'tv' else 'Scegli il video')
    return choose(eps, heading, lambda it: (fonti.clean_title(it), '', it.thumbnail or it.contentThumbnail),
                  preselect=guess)


def tag_for_trakt(item, wanted):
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
        return
    info['mediatype'] = 'episode'
    info['tvshowtitle'] = wanted.title
    info['season'] = wanted.season
    info['episode'] = wanted.episode
    info['title'] = wanted.episode_title or 'Episodio %s' % wanted.episode
    item.contentType = 'episode'
    item.contentSerieName = wanted.title
    item.contentSeason, item.contentEpisodeNumber = wanted.season, wanted.episode


def play_with_s4me(target, wanted=None):
    real_action = target.action
    target = target.clone(action='play_from_library', next_action=real_action)
    if wanted is not None:
        tag_for_trakt(target, wanted)
    url = 'plugin://%s/?%s' % (S4ME_ID, target.tourl())
    log('handing over to S4Me: channel=%s action=%s S%sE%s "%s"' % (
        target.channel, real_action, target.infoLabels.get('season'), target.infoLabels.get('episode'), target.title))
    if HANDLE >= 0:
        xbmcplugin.setResolvedUrl(HANDLE, True, xbmcgui.ListItem(path=url))
    else:
        xbmc.executebuiltin('PlayMedia(%s)' % url)


# ---------------------------------------------------------------- liste per i widget

TMDB_ORIGINAL = re.compile(r'(image\.tmdb\.org/t/p/)original/')


def shrink(value, size):
    """Sostituisce le immagini TMDB a piena risoluzione con una versione ridotta."""
    if isinstance(value, str):
        return TMDB_ORIGINAL.sub(r'\g<1>%s/' % size, value)
    if isinstance(value, list):
        return [shrink(v, size) for v in value]
    return value


def shrink_item(it):
    it.thumbnail = shrink(it.thumbnail, 'w500')
    it.fanart = shrink(it.fanart, 'w1280')
    for key in list(it.infoLabels.keys()):
        size = 'w1280' if any(k in key for k in ('fanart', 'landscape', 'backdrop')) else 'w500'
        it.infoLabels[key] = shrink(it.infoLabels[key], size)


def list_s4me():
    """Lista di un canale S4Me per i widget, con immagini leggere.

    S4Me chiede sempre a TMDB le immagini "original" (anche 4K): su una TV con 1 GB
    di RAM, decodificarne decine per i widget fa chiudere Kodi. Qui il ponte esegue
    la stessa funzione del canale, riduce gli URL delle immagini e fa disegnare la
    lista a S4Me stesso, con link che puntano a S4Me: aprire un elemento e' identico
    ad aprirlo da S4Me.
    """
    from core.item import Item
    from platformcode import platformtools
    item = Item().fromurl(PARAMS['item'])
    module = platformtools.channelImport(item.channel)
    itemlist = getattr(module, item.action)(item) or []
    for it in itemlist:
        shrink_item(it)
    sys.argv[0] = 'plugin://%s/' % S4ME_ID  # i link degli elementi vanno a S4Me
    platformtools.render_items(itemlist, item)


# ---------------------------------------------------------------- film ed episodi

def make_target():
    import fonti
    kind = 'movie' if PARAMS['type'] == 'movie' else 'tv'
    target = fonti.Target(kind, PARAMS['tmdb'], fonti.to_int(PARAMS.get('season')),
                          fonti.to_int(PARAMS.get('episode')), PARAMS.get('title', ''), PARAMS.get('year'))
    try:
        target.load()
    except Exception as e:   # rete o TMDB non raggiungibile: si prosegue col titolo ricevuto
        log('tmdb lookup failed: %s' % e)
    if not target.names and target.title:
        target.names.add(fonti.norm(target.title))
    return target


def heading_for(target):
    if target.kind == 'movie':
        return '%s%s' % (target.title, ' (%s)' % target.year if target.year else '')
    head = '%s · S%02dE%02d' % (target.title, target.season or 0, target.episode or 0)
    if target.episode_title:
        head += ' · ' + target.episode_title
    return head


def run_debug(target):
    """Ricerca senza finestra: scrive in kodi.log i tempi e le fonti trovate."""
    import fonti
    started = time.time()
    search = fonti.Search(target, lambda src: log('DEBUG +%.1fs %s | %s | %s | %s' % (
        time.time() - started, src.channel, src.lang, src.detail, fonti.clean_title(src.item))))
    search.start()
    while not search.finished and time.time() - started < 240:
        xbmc.sleep(200)
    log('DEBUG finished=%s after %.1fs, %d sources' % (search.finished, time.time() - started, search.found))
    if HANDLE >= 0:
        xbmcplugin.endOfDirectory(HANDLE, succeeded=True)


def play():
    import fonti
    import finestra
    target = make_target()
    if PARAMS.get('debug'):
        return run_debug(target)
    mode = 'movie' if target.kind == 'movie' else 'tvshow'
    search = fonti.Search(target, None)
    choice = finestra.choose_source(search, heading_for(target), channel_info, 'Cerca a mano in Stream4Me')
    if choice is None:
        cancel_resolve()
        return
    if choice == 'manual':
        cancel_resolve()
        open_manual_search(mode, target.query)
        return
    item = choice.item
    if choice.needs_choice:
        item = pick_by_hand(choice, target)
        if item is None:
            cancel_resolve()
            notify('Nessun episodio trovato su questo sito')
            return
    play_with_s4me(item, target)


def root_menu():
    """Menu mostrato aprendo l'addon dalla lista dei programmi/video."""
    base = 'plugin://plugin.video.s4me.bridge/'
    icon = os.path.join(xbmcvfs.translatePath(xbmcaddon.Addon().getAddonInfo('path')), 'icon.png')
    entries = [
        ('Configura tutto', 'Prima installazione: dipendenze, player, home e skin', base + '?mode=setup'),
        ('Collega Trakt', 'Autorizza TMDb Helper e lo scrobbling di Trakt', base + '?mode=trakt'),
        ('Apri Stream4Me', 'Il menu originale di Stream4Me', 'plugin://%s/' % S4ME_ID),
    ]
    for label, plot, url in entries:
        li = xbmcgui.ListItem(label)
        li.setArt({'icon': icon, 'thumb': icon})
        li.getVideoInfoTag().setPlot(plot)
        is_folder = url == 'plugin://%s/' % S4ME_ID
        if not is_folder:                      # azione: Kodi esegue l'addon, non apre una cartella
            li.setProperty('IsPlayable', 'false')
        xbmcplugin.addDirectoryItem(HANDLE, url, li, isFolder=is_folder)
    xbmcplugin.endOfDirectory(HANDLE)


def main():
    mode = PARAMS.get('mode')
    if mode in ('setup', 'trakt'):
        import setup
        setup.run() if mode == 'setup' else setup.authorize_trakt()
        return
    if not PARAMS:
        root_menu()
        return
    if mode == 'lista' and PARAMS.get('item'):
        load_s4me()
        try:
            list_s4me()
        except Exception:
            import traceback
            log(traceback.format_exc())
            xbmcplugin.endOfDirectory(HANDLE, succeeded=False)
        return

    if PARAMS.get('type') not in ('movie', 'episode') or not PARAMS.get('tmdb'):
        cancel_resolve()
        notify('Apri un titolo da TMDb Helper e premi Riproduci')
        return
    load_s4me()
    play()


try:
    main()
except Exception:
    import traceback
    log(traceback.format_exc())
    cancel_resolve()
    notify('Errore: vedi kodi.log')
