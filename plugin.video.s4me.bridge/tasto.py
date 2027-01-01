# -*- coding: utf-8 -*-
"""Il tasto "precedente" del menu del video, nella skin, porta all'episodio precedente.

Kodi lo passa prima al lettore, che negli streaming divisi in segmenti lo ignora: dalla coda,
come si fa per "successivo" (prossimo.py), non si puo' intercettare. Si cambia quindi la sua
riga nella skin: avvisa il ponte solo durante un episodio aperto dal ponte che ne ha uno prima
(proprieta' AVAILABLE), altrimenti fa quello di sempre. Un aggiornamento della skin rimette la
riga originale: il servizio ricontrolla a ogni avvio. Senza la modifica il resto funziona.
"""
import os

import xbmc
import xbmcvfs

import comune
from home import SKIN
from prossimo import AVAILABLE, PRESSED, PREVIOUS

FILE = 'special://home/addons/%s/1080i/Includes_OSD.xml' % SKIN
OLD = '<onclick>PlayerControl(Previous)</onclick>'
NEW = ('<onclick condition="String.IsEmpty(Window(home).Property({0}))">PlayerControl(Previous)</onclick>'
       '<onclick condition="!String.IsEmpty(Window(home).Property({0}))">SetProperty({1},{2},home)</onclick>'
       ).format(AVAILABLE, PRESSED, PREVIOUS)


def install():
    """True se la skin e' stata cambiata, e va ricaricata."""
    path = xbmcvfs.translatePath(FILE)
    if xbmc.getSkinDir() != SKIN or not os.path.exists(path):
        return False
    with open(path, 'rb') as f:
        data = f.read()
    count = data.count(OLD.encode())
    if not count:
        return False
    with open(path + '.nuovo', 'wb') as f:
        f.write(data.replace(OLD.encode(), NEW.encode()))
    os.replace(path + '.nuovo', path)
    comune.log('skin: previous button changed in %d places' % count)
    return True
