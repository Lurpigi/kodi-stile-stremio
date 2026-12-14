# -*- coding: utf-8 -*-
"""Disegna le righe della home gia' pronte sul disco.

Qui non si importano re, json, urllib, threading ne' altri moduli del ponte: sulla TV di prova
costano 0,2 s a riga, cioe' piu' di tutto il resto, e all'avvio di Kodi le righe si contendono
il processore con i servizi di tutti gli addon. Per lo stesso motivo le copie sono in formato
marshal e non JSON. Le liste le prepara righe.py.
"""
import marshal
import os
import time

import xbmc
import xbmcgui
import xbmcplugin
import xbmcvfs

ROWS = 'special://profile/addon_data/plugin.video.s4me.bridge/righe/'
EXPIRED = 's4me_ponte.righe.scadute'        # ids separati da virgola: le aggiorna il servizio
# Le righe personali (in corso, prossimi episodi) cambiano ogni volta che si guarda qualcosa.
PERSONAL = ('film_continua', 'serie_continua', 'serie_prossimi', 'anime_continua', 'anime_prossimi')
FRESH_PERSONAL = 20 * 60                    # oltre, la riga si mostra e poi si aggiorna
FRESH = 3 * 3600


def log(msg):
    xbmc.log('[s4me.bridge] %s' % msg, xbmc.LOGINFO)


# ---------------------------------------------------------------- copie sul disco

def copy_file(row):
    return os.path.join(xbmcvfs.translatePath(ROWS), row + '.dat')


def read_copy(row):
    """La copia della riga ({'items': [...], ...}) o None."""
    try:
        with open(copy_file(row), 'rb') as f:
            data = marshal.loads(f.read())
    except (OSError, ValueError, EOFError, TypeError):
        return None
    return data if isinstance(data, dict) and 'items' in data else None


def write_copy(row, data):
    """Scrive accanto e poi scambia: chi legge non trova mai un file a meta'."""
    path = copy_file(row)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = '%s.%d.tmp' % (path, time.time_ns())
    with open(tmp, 'wb') as f:
        f.write(marshal.dumps(data))
    os.replace(tmp, path)


def fresh_for(row):
    return FRESH_PERSONAL if row in PERSONAL else FRESH


def expired():
    return [r for r in xbmcgui.Window(10000).getProperty(EXPIRED).split(',') if r]


def mark_expired(rows):
    home, now = xbmcgui.Window(10000), expired()
    home.setProperty(EXPIRED, ','.join(now + [r for r in rows if r not in now]))


# ---------------------------------------------------------------- disegno

def ready_row(query, handle):
    """Disegna la riga chiesta se c'e' la copia. False: la deve preparare principale.py."""
    started = time.time()
    params = dict(p.split('=', 1) for p in query[1:].split('&') if '=' in p)
    if params['mode'] == 'libreria':
        row = 'libreria_' + params.get('tipo', '')
    else:
        row = params.get('id', '')
    if not row.replace('_', '').isalnum():
        return False
    data = read_copy(row)
    if data is None:
        return False
    if params['mode'] == 'libreria':
        # v: impronta della videoteca, scritta dal servizio solo quando non e' quella della copia
        if params.get('v') not in (None, '', data.get('stamp')):
            return False
    elif time.time() - data['time'] > fresh_for(row):
        mark_expired([row])
    draw(data['items'], handle)
    log('riga %s: %d items in %.2fs' % (row, len(data['items']), time.time() - started))
    return True


def draw(items, handle):
    """Disegna gli elementi preparati da righe.py e libreria.py."""
    entries = []
    for it in items:
        li = xbmcgui.ListItem(it['label'], it.get('label2', ''), offscreen=True)
        li.setArt(it['art'])
        tag = li.getVideoInfoTag()
        info = it['info']
        tag.setMediaType(info.get('type') or 'video')
        tag.setTitle(info.get('title') or it['label'])
        tag.setPlot(info.get('plot') or '')
        if info.get('tmdb'):
            tag.setUniqueIDs({'tmdb': str(info['tmdb'])}, 'tmdb')
            li.setProperty('tmdb_id', str(info['tmdb']))
            li.setProperty('tvshow.tmdb_id', str(info['tmdb']))
        if info.get('year'):
            tag.setYear(int(info['year']))
        if info.get('rating'):
            tag.setRating(float(info['rating']))
        if info.get('genre'):
            tag.setGenres(info['genre'])
        if info.get('runtime'):
            tag.setDuration(int(info['runtime']))
        if info.get('premiered'):
            tag.setPremiered(info['premiered'])
        if info.get('show'):
            tag.setTvShowTitle(info['show'])
        if info.get('season') is not None:
            tag.setSeason(int(info['season']))
        if info.get('episode') is not None:
            tag.setEpisode(int(info['episode']))
        if info.get('playcount'):
            tag.setPlaycount(int(info['playcount']))
        if not it.get('folder'):
            # azione, non video: l'avvia il ponte. Come "video", chiudere la finestra delle fonti
            # senza scegliere farebbe comparire a Kodi "Riproduzione fallita"
            li.setProperty('IsPlayable', 'false')
        if it.get('menu'):
            li.addContextMenuItems([tuple(m) for m in it['menu']])
        entries.append((it['url'], li, bool(it.get('folder'))))
    xbmcplugin.setContent(handle, 'videos')
    xbmcplugin.addSortMethod(handle, xbmcplugin.SORT_METHOD_UNSORTED)
    xbmcplugin.addDirectoryItems(handle, entries, len(entries))
    xbmcplugin.endOfDirectory(handle, succeeded=True, cacheToDisc=False)
