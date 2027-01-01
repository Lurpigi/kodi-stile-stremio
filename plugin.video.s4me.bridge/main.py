# -*- coding: utf-8 -*-
"""Punto d'ingresso dell'addon, tenuto minuscolo di proposito.

Kodi avvia un processo Python per ogni riga della home (una quindicina insieme all'avvio) e
ricompila questo file ogni volta. Le righe gia' pronte si disegnano qui con il minimo
indispensabile (disegna.py); tutto il resto sta in principale.py, che Python tiene compilato.
"""
import sys


def ready_row():
    query = sys.argv[2] if len(sys.argv) > 2 else ''
    if not query.startswith(('?mode=riga&', '?mode=libreria&')):
        return False
    import disegna
    return disegna.ready_row(query, int(sys.argv[1]))


def next_episode():
    """Il tasto "successivo" del menu del video: Kodi chiede l'elemento messo in coda da prossimo.py.

    Si avvisa il processo che segue il video (avvio.follow) e, quando ha coperto lo schermo, si
    risponde "niente": Kodi ferma il video e, con la coda vuota, non mostra errori.
    """
    if len(sys.argv) < 3 or sys.argv[2] != '?mode=prossimo':
        return False
    import xbmc
    import xbmcgui
    import xbmcplugin
    if xbmc.Player().isPlayingVideo():
        home = xbmcgui.Window(10000)
        home.setProperty('s4me.bridge.next', 'prossimo')
        for _ in range(20):
            if not home.getProperty('s4me.bridge.next'):
                break
            xbmc.sleep(100)
    xbmc.PlayList(xbmc.PLAYLIST_VIDEO).clear()
    xbmcplugin.setResolvedUrl(int(sys.argv[1]), False, xbmcgui.ListItem())
    return True


if not next_episode() and not ready_row():
    import principale
    principale.run()
