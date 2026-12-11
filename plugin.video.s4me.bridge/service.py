# -*- coding: utf-8 -*-
"""Servizio del ponte.

- Allinea la voce Libreria del menu alle impostazioni quando cambiano, e ogni 10 secondi
  controlla se nella videoteca di Stream4Me e' cambiato qualcosa (vedi libreria.py).
- All'avvio di Kodi controlla se c'e' una nuova versione del ponte (vedi aggiorna.py).
  Aspetta un minuto e mezzo: all'avvio la home carica tutte le righe insieme e su una TV
  lenta ogni secondo di processore conta.
"""
import time

import xbmc
import xbmcaddon

import libreria

START_DELAY = 90
WATCH_EVERY = 10          # secondi tra due controlli della videoteca (solo con la Libreria attiva)


def log(msg):
    xbmc.log('[s4me.bridge] %s' % msg, xbmc.LOGINFO)


class Monitor(xbmc.Monitor):
    def onSettingsChanged(self):
        try:
            libreria.sync(log)
        except Exception as e:
            log('libreria sync failed: %s' % e)


def watch_library():
    try:
        libreria.watch()
    except Exception as e:
        log('libreria watch failed: %s' % e)


def main():
    monitor = Monitor()
    libreria.set_window_property(libreria.enabled())
    watch_library()
    started = time.time()
    update_checked = False
    while not monitor.waitForAbort(WATCH_EVERY):
        watch_library()
        if not update_checked and time.time() - started >= START_DELAY:
            update_checked = True
            if xbmcaddon.Addon().getSettingBool('auto_update'):
                import aggiorna
                aggiorna.run_kodi(interactive=False)


main()
