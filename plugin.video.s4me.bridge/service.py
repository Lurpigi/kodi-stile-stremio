# -*- coding: utf-8 -*-
"""Servizio del ponte.

- Allinea la voce Libreria del menu alle impostazioni quando cambiano, e ogni 10 secondi
  controlla se nella videoteca di Stream4Me e' cambiato qualcosa (vedi libreria.py).
- Aggiorna le righe scadute della home, quando non si sta guardando un video, e quelle
  personali dopo ogni video (vedi righe.py). Il lavoro lo fa un processo a parte, che finisce.
- All'avvio di Kodi sistema il tasto "precedente" della skin (vedi tasto.py) e controlla se c'e' una nuova versione del ponte (vedi aggiorna.py).

All'avvio la home carica tutte le righe insieme, mentre partono i servizi di tutti gli addon, e
Python usa un solo core per tutti: qui si aspetta, prima ancora di importare gli altri moduli.
"""
import time

import xbmc
import xbmcaddon
import xbmcgui

QUIET = 15                # secondi dopo l'avvio in cui non si fa niente
START_DELAY = 90          # prima di cercare aggiornamenti del ponte
TICK = 10                 # tra due controlli
ROWS_DELAY = 25           # dopo l'avvio, prima di aggiornare le righe
AFTER_VIDEO = 20          # dopo un video: il tempo che Trakt registri la visione


class Monitor(xbmc.Monitor):
    def onSettingsChanged(self):
        import libreria
        from comune import log
        attempt(libreria.sync, log)


class Player(xbmc.Player):
    """Ricorda quando e' finito l'ultimo video."""
    ended = None

    def onAVStarted(self):
        self.ended = None

    def onPlayBackStopped(self):
        self.ended = time.time()

    onPlayBackEnded = onPlayBackStopped


def attempt(function, *args):
    try:
        return function(*args)
    except Exception:
        from comune import log_error
        log_error('service: %s failed' % function.__name__)


def main():
    monitor, player = Monitor(), Player()
    started = time.time()
    if xbmcaddon.Addon().getSettingBool('show_library'):        # menu contestuale (libreria.py)
        xbmcgui.Window(10000).setProperty('s4me_ponte.libreria', 'true')
    if monitor.waitForAbort(QUIET):
        return
    import disegna
    import home
    import libreria
    import memoria
    import righe
    import tasto
    from comune import BRIDGE
    changed = [attempt(home.migrate), attempt(tasto.install)]
    if any(changed) and not player.isPlayingVideo():
        home.reload_skin()
    attempt(libreria.watch)
    update_checked = False
    while not monitor.waitForAbort(TICK):
        attempt(libreria.watch)
        if player.ended and time.time() - player.ended >= AFTER_VIDEO:
            player.ended = None
            righe.after_video()
        if time.time() - started >= ROWS_DELAY and disegna.expired() and righe.can_refresh() and not player.isPlayingVideo():
            xbmc.executebuiltin('RunPlugin(%s?mode=righe_aggiorna)' % BRIDGE)
        if not update_checked and time.time() - started >= START_DELAY:
            update_checked = True
            attempt(memoria.clean)
            if xbmcaddon.Addon().getSettingBool('auto_update'):
                import aggiorna
                attempt(aggiorna.run_kodi, False)


main()
