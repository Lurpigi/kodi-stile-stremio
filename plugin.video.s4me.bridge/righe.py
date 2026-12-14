# -*- coding: utf-8 -*-
"""Righe della home: copie pronte delle liste di TMDb Helper e di Stream4Me.

Perche' non usare direttamente le loro liste:
- all'avvio Kodi le chiede tutte insieme e ognuna costa diversi secondi. Qui si mostra subito
  l'ultima copia (disegna.py) e si aggiorna dopo, una riga alla volta, a home gia' usabile;
- i titoli si aprono direttamente nel ponte: film ed episodi partono senza passare da TMDb
  Helper (~3 s in meno), le serie aprono la scheda unica (serie.py);
- le immagini di Stream4Me, "original" fino al 4K, si riducono: decine di immagini cosi'
  grandi facevano chiudere Kodi su una TV con 1 GB di RAM.

Kodi ricarica una riga solo quando cambia il suo indirizzo, che contiene una proprieta' della
finestra home (REVISION + id della riga): quando il contenuto cambia, si cambia la proprieta'.
"""
import base64
import json
import os
import re
import time
from urllib.parse import parse_qsl, urlencode, unquote

import xbmc
import xbmcgui

import comune
from comune import BRIDGE, S4ME, TMDBH, log, log_error
from disegna import EXPIRED, PERSONAL, copy_file, draw, expired, mark_expired, read_copy, write_copy

REVISION = 's4me_ponte.riga.'               # + id della riga
REFRESHING = 's4me_ponte.righe.in_corso'    # un aggiornamento alla volta

# Anime = serie giapponesi. Il genere "Animation" non basta: comprende anche I Simpson o Arcane.
# TMDb Helper accetta un solo filtro e una sola esclusione per lista, quindi si divide per paese:
# la riga Anime tiene le serie giapponesi, la riga Serie TV le esclude, e ogni serie finisce in una
# sola delle due. Il paese e' "Japan" in Continua a guardare e "JP" in altre liste: si filtra su
# entrambi (TMDb Helper separa i valori con " / ", e confronta con "contiene", senza maiuscole).
_GIAPPONE = 'Japan / JP'
_SOLO_ANIME = {'filter_key': 'country', 'filter_value': _GIAPPONE}
_SENZA_ANIME = {'exclude_key': 'country', 'exclude_value': _GIAPPONE}


def _tmdbh(info, tmdb_type, **extra):
    return {'tmdbh': dict({'info': info, 'tmdb_type': tmdb_type}, **extra)}


def _s4me(channel, action, path, kind, args=''):
    return {'s4me': {'channel': channel, 'action': action, 'args': args, 'extra': kind,
                     'infoLabels': {'mediatype': kind}}, 'path': path}


ROWS = {
    'film_continua': _tmdbh('sync_ondeck', 'movie'),
    'film_consigliati': _tmdbh('trakt_recommendations', 'movie'),
    'film_tendenza': _tmdbh('trakt_trending', 'movie'),
    'film_visti': _tmdbh('trakt_mostviewers', 'movie'),
    'film_sc': _s4me('streamingcommunity', 'peliculas', '/it/movies', 'movie', 1),
    'serie_continua': _tmdbh('sync_ondeck', 'tv', **_SENZA_ANIME),
    'serie_prossimi': _tmdbh('sync_nextepisodes', 'tv', **_SENZA_ANIME),
    'serie_consigliate': _tmdbh('trakt_recommendations', 'tv'),
    'serie_tendenza': _tmdbh('trakt_trending', 'tv'),
    'serie_sc': _s4me('streamingcommunity', 'peliculas', '/it/tv-shows', 'tvshow', 1),
    'anime_continua': _tmdbh('sync_ondeck', 'tv', **_SOLO_ANIME),
    'anime_prossimi': _tmdbh('sync_nextepisodes', 'tv', **_SOLO_ANIME),
    'anime_unity': _s4me('animeunity', 'news', '', 'movie'),
}


def row_path(row):
    """Indirizzo della riga nella home."""
    return '%s?mode=riga&id=%s&v=$INFO[Window(Home).Property(%s)]' % (BRIDGE, row, REVISION + row)


def keep(row, items, **extra):
    """Scrive la copia della riga e ritorna gli elementi come si rileggeranno: solo tipi semplici."""
    items = json.loads(json.dumps(items, ensure_ascii=False))
    write_copy(row, dict(extra, time=time.time(), items=items))
    return items


# ---------------------------------------------------------------- mostrare una riga

def show(row, handle):
    """Riga senza copia (la prima volta): si aspetta la lista. Le altre le disegna disegna.py."""
    if row not in ROWS:
        raise ValueError('riga sconosciuta: %s' % row)
    data = read_copy(row)
    draw(data['items'] if data else keep(row, fetch(row)), handle)


def old_list(text):
    """La riga che corrisponde a un elemento di Stream4Me delle home prima della 0.7, o None."""
    wanted = json.loads(base64.b64decode(unquote(text)).decode('utf-8'))
    kind = (wanted.get('infoLabels') or {}).get('mediatype')
    for row, spec in ROWS.items():
        item = spec.get('s4me')
        if item and item['channel'] == wanted.get('channel') and item['action'] == wanted.get('action') \
                and item['extra'] == kind:
            return row
    return None


def show_old(text, handle):
    """mode=lista: le stesse righe, col nuovo sistema."""
    show(old_list(text), handle)


# ---------------------------------------------------------------- indirizzi del ponte

def movie_url(tmdb, title='', year=None):
    return bridge_url(type='movie', tmdb=tmdb, title=title, year=year)


def episode_url(tmdb, season, episode, title='', year=None):
    return bridge_url(type='episode', tmdb=tmdb, season=season, episode=episode, title=title, year=year)


def show_url(tmdb, title=''):
    return bridge_url(mode='serie', tmdb=tmdb, title=title)


def bridge_url(**params):
    return BRIDGE + '?' + urlencode({k: v for k, v in params.items() if v not in (None, '')})


# ---------------------------------------------------------------- preparare una riga

def fetch(row):
    spec = ROWS[row]
    return _from_tmdbh(spec['tmdbh']) if 'tmdbh' in spec else _from_s4me(spec)


TMDBH_FIELDS = ['title', 'art', 'plot', 'year', 'uniqueid', 'playcount', 'season', 'episode', 'showtitle',
                'rating', 'genre', 'premiered', 'runtime', 'customproperties']
ART = ('poster', 'fanart', 'landscape', 'clearlogo', 'thumb', 'icon', 'tvshow.poster', 'tvshow.fanart',
       'tvshow.landscape', 'tvshow.clearlogo', 'season.poster')
# voci del menu contestuale di TMDb Helper che restano utili (le altre riguardano i suoi player)
TMDBH_MENU = (('sync_options', 'Trakt'), ('related_lists', 'Liste correlate'))


def tmdbh_directory(params):
    """Lista di TMDb Helper, chiesta a Kodi. None se la richiesta fallisce."""
    answer = json.loads(xbmc.executeJSONRPC(json.dumps({
        'jsonrpc': '2.0', 'id': 1, 'method': 'Files.GetDirectory',
        'params': {'directory': TMDBH + '?' + urlencode(params), 'media': 'video', 'properties': TMDBH_FIELDS}})))
    if 'result' not in answer:
        return None
    return answer['result'].get('files') or []


def _from_tmdbh(params):
    files = tmdbh_directory(params)
    if files is None:                       # anche una lista vuota ("niente in corso") arriva come errore
        log('tmdb helper: no list for %s' % params)
        return []
    items = []
    for f in files:
        query = dict(parse_qsl(f.get('file', '').split('?', 1)[-1]))
        tmdb = query.get('tmdb_id')
        kind = f.get('type')
        if not tmdb or kind not in ('movie', 'tvshow', 'episode'):
            continue                        # "pagina successiva"
        title, year = f.get('title') or f.get('label'), f.get('year')
        info = {'type': kind, 'tmdb': tmdb, 'title': title, 'plot': f.get('plot'), 'year': year,
                'rating': f.get('rating'), 'genre': f.get('genre'), 'runtime': f.get('runtime'),
                'premiered': f.get('premiered'), 'playcount': f.get('playcount')}
        entry = {'label': f.get('label') or title, 'info': info, 'art': _art(f.get('art') or {}),
                 'menu': _tmdbh_menu(f.get('customproperties') or {})}
        if kind == 'movie':
            entry['url'] = movie_url(tmdb, title, year)
        elif kind == 'episode':
            show = f.get('showtitle') or ''
            info.update(show=show, season=f.get('season'), episode=f.get('episode'))
            entry['url'] = episode_url(tmdb, f.get('season'), f.get('episode'), show)
            entry['menu'].insert(0, ['Apri la scheda della serie', 'RunPlugin(%s)' % show_url(tmdb, show)])
        else:
            info['show'] = title
            entry['url'] = show_url(tmdb, title)
        items.append(entry)
    return items


def _art(art):
    """Indirizzi diretti: Kodi li restituisce nella forma image://<indirizzo codificato>/."""
    result = {}
    for key in ART:
        value = art.get(key) or ''
        if value.startswith('image://'):
            value = unquote(value[8:].rstrip('/'))
        if value.startswith('http'):
            result[key] = value
    return result


def _tmdbh_menu(props):
    actions = [v for k, v in props.items() if k.lower().startswith('contextmenuaction')]
    menu = []
    for word, label in TMDBH_MENU:
        action = next((a for a in actions if word in a), None)
        if action:
            menu.append([label, action])
    return menu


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


def _from_s4me(spec):
    comune.load_s4me()
    import fonti
    import veloce
    veloce.install()
    from core.item import Item
    from platformcode import platformtools
    data = dict(spec['s4me'])
    module = platformtools.channelImport(data['channel'])
    veloce.prepare_channel(module)
    item = Item(url=(getattr(module, 'host', '') or '') + spec['path'], folder=True, **data)
    items = []
    for it in getattr(module, item.action)(item) or []:
        shrink_item(it)
        info, kind = it.infoLabels, it.contentType
        title = re.sub(r'\s+', ' ', re.sub(r'\[/?(?:B|I|COLOR[^\]]*)\]', '', it.title or '')).strip()
        if not it.action or (not info.get('tmdb_id') and it.action == item.action):
            continue                        # "pagina successiva"
        art = {'poster': it.thumbnail, 'thumb': it.thumbnail, 'icon': it.thumbnail,
               'fanart': it.fanart or info.get('fanart') or ''}
        entry = {'label': title, 'art': {k: v for k, v in art.items() if v}, 'info': {
            'type': kind if kind in ('movie', 'tvshow', 'episode') else 'video',
            'tmdb': info.get('tmdb_id') or '', 'title': title, 'plot': info.get('plot') or it.plot or '',
            'year': fonti.to_int(info.get('year')), 'rating': number(info.get('rating')),
            'show': it.contentSerieName or ''}}
        if kind == 'tvshow' and info.get('tmdb_id'):
            entry['url'] = show_url(info['tmdb_id'], it.contentSerieName or title)
        elif it.action == 'findvideos':
            entry['url'] = bridge_url(mode='apri', item=it.tourl())
        else:
            entry.update(url=S4ME + '?' + it.tourl(), folder=True)
        items.append(entry)
    return items


def number(value):
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


# ---------------------------------------------------------------- aggiornamento

def after_video():
    """Dopo un video: le righe personali sono da rifare, con i dati di Trakt di adesso.

    TMDb Helper chiede a Trakt se c'e' qualcosa di nuovo al massimo ogni 10 minuti, e tiene la
    risposta in una proprieta' della home. La svuota solo per i video avviati da lui: senza farlo
    qui, un episodio appena iniziato non compariva in "Continua a guardare".
    """
    xbmcgui.Window(10000).clearProperty('TMDbHelper.TraktNewSyncLastActivities.trakt')
    mark_expired(personal_in_use())


def personal_in_use():
    """Righe personali gia' mostrate almeno una volta."""
    return [r for r in PERSONAL if os.path.exists(copy_file(r))]


def refresh_expired():
    """Rifa' le righe scadute, una alla volta (processo avviato dal servizio)."""
    home, monitor = xbmcgui.Window(10000), xbmc.Monitor()
    if not can_refresh():
        return
    while not monitor.abortRequested():
        rows = expired()
        if not rows or xbmc.Player().isPlayingVideo() or comune.busy.now():
            break
        home.setProperty(REFRESHING, str(int(time.time())))
        home.setProperty(EXPIRED, ','.join(rows[1:]))
        if rows[0] in ROWS:
            try:
                refresh(rows[0])
            except Exception:
                log_error('riga %s: refresh failed' % rows[0])
        if monitor.waitForAbort(0.5):
            break
    home.clearProperty(REFRESHING)


def can_refresh():
    return not comune.recent(REFRESHING, 120) and not comune.busy.now()


def refresh(row):
    """Nuova copia della riga; se il contenuto e' cambiato la home la ricarica."""
    started = time.time()
    old = read_copy(row) or {}
    items = fetch(row)
    if not items and old.get('items') and row not in PERSONAL:      # sito o Trakt non raggiungibili
        log('riga %s: empty answer, keeping the old one' % row)
        items = old.get('items') or []
    items = keep(row, items)
    changed = items != old.get('items')
    if changed:
        xbmcgui.Window(10000).setProperty(REVISION + row, str(int(time.time())))
        if not old.get('items'):
            show_again()
    log('riga %s: refreshed, %d items, changed=%s, in %.1fs' % (row, len(items), changed, time.time() - started))


def show_again():
    """Una riga vuota e' nascosta, e la skin non ricarica le righe nascoste: serve tutta la home."""
    if xbmc.getCondVisibility('Window.IsActive(home) + !System.HasActiveModalDialog + !Player.HasVideo'):
        xbmc.executebuiltin('ReloadSkin()')
