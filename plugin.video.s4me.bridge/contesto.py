# -*- coding: utf-8 -*-
"""Menu contestuale "Aggiungi alla libreria di Stream4Me" sui titoli di TMDb Helper.

Kodi lo mostra solo se la Libreria e' attiva nelle impostazioni del ponte (addon.xml).
Su un episodio (es. "Continua a guardare") aggiunge la sua serie.
"""
import sys
from urllib.parse import urlencode

import xbmc
import xbmcgui


def main():
    li = sys.listitem
    tag = li.getVideoInfoTag()
    kind = tag.getMediaType()
    if kind == 'movie':
        tmdb, title = tag.getUniqueID('tmdb') or li.getProperty('tmdb_id'), tag.getTitle()
    elif kind == 'tvshow':
        tmdb, title = tag.getUniqueID('tmdb') or li.getProperty('tmdb_id'), tag.getTVShowTitle() or tag.getTitle()
    elif kind in ('season', 'episode'):
        tmdb, title = li.getProperty('tvshow.tmdb_id'), tag.getTVShowTitle()
    else:
        tmdb, title = '', ''
    if not tmdb:
        xbmcgui.Dialog().notification('S4Me Ponte', 'Titolo senza ID TMDB', xbmcgui.NOTIFICATION_WARNING, 4000)
        return
    params = {'mode': 'aggiungi', 'type': 'movie' if kind == 'movie' else 'tv', 'tmdb': tmdb,
              'title': title or li.getLabel()}
    if kind in ('movie', 'tvshow') and tag.getYear() > 0:
        params['year'] = tag.getYear()
    xbmc.executebuiltin('RunPlugin(plugin://plugin.video.s4me.bridge/?%s)' % urlencode(params))


main()
