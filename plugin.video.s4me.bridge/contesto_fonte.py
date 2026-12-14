# -*- coding: utf-8 -*-
"""Menu contestuale "Scegli un'altra fonte" su film ed episodi: apre la finestra delle fonti
senza far partire da sola quella usata l'ultima volta."""
import sys
from urllib.parse import urlencode

import xbmc

BRIDGE = 'plugin://plugin.video.s4me.bridge/?'


def main():
    li = sys.listitem
    path = li.getPath()
    if not path.startswith(BRIDGE):           # titolo di TMDb Helper
        tag = li.getVideoInfoTag()
        if tag.getMediaType() == 'movie':
            params = {'type': 'movie', 'tmdb': tag.getUniqueID('tmdb') or li.getProperty('tmdb_id'),
                      'title': tag.getTitle()}
        else:
            params = {'type': 'episode', 'tmdb': li.getProperty('tvshow.tmdb_id'), 'season': tag.getSeason(),
                      'episode': tag.getEpisode(), 'title': tag.getTVShowTitle()}
        if not params['tmdb']:
            return
        path = BRIDGE + urlencode(params)
    xbmc.executebuiltin('RunPlugin("%s&scegli=1")' % path)


main()
