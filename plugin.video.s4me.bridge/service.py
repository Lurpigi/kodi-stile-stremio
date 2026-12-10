# -*- coding: utf-8 -*-
"""All'avvio di Kodi controlla se c'e' una nuova versione del ponte (vedi aggiorna.py).

Aspetta un minuto e mezzo: all'avvio la home carica tutte le righe insieme e su una TV
lenta ogni secondo di processore conta. Poi controlla una volta e termina.
"""
import xbmc
import xbmcaddon

START_DELAY = 90


def main():
    if xbmc.Monitor().waitForAbort(START_DELAY):
        return
    if not xbmcaddon.Addon().getSettingBool('auto_update'):
        return
    import aggiorna
    aggiorna.run_kodi(interactive=False)


main()
