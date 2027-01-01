# -*- coding: utf-8 -*-
"""Passaggio al prossimo episodio, o al precedente, mentre si guarda un video. Lo usa avvio.follow().

Due modi; al prossimo si passa solo se esiste ed e' gia' uscito:
  - in ogni momento, i tasti "successivo" e "precedente" del menu del video. Il primo (anche dal
    telecomando) chiede a Kodi l'elemento dopo della coda, dove c'e' un indirizzo del ponte
    (Queue, main.next_episode); il secondo avvisa il ponte dalla skin (tasto.py);
  - verso la fine, un pulsante sopra il video. Ha il fuoco: OK passa all'episodio dopo,
    Indietro lo nasconde e il telecomando torna al video.
"""
import threading
import time

import xbmc
import xbmcaddon
import xbmcgui

import comune
import tmdb_dati

ACTION_BACK = (9, 10, 92, 110)
# secondi dalla fine, nello stesso ordine dei valori in resources/settings.xml
SECONDS = (None, 30, 60, 120, 180, 300, 0)
ANIME, SERIES = 120, 60             # Automatico: sigla finale e anticipazioni, o soli titoli di coda
SHORTEST = 240                      # sotto questa durata (secondi) niente pulsante
FREE = 'Window.IsActive(fullscreenvideo) + !Window.IsVisible(videoosd) + !System.HasActiveModalDialog'

NEXT, PREVIOUS = 'prossimo', 'precedente'
URL = comune.BRIDGE + '?mode=' + NEXT
# proprieta' della home
PRESSED = 's4me.bridge.next'            # quale tasto: la scrivono main.next_episode e la skin
AVAILABLE = 's4me.bridge.previous'      # c'e' un episodio prima: la legge la skin
LAST_SECONDS = 4                    # a fine video Kodi aprirebbe da solo l'elemento in coda


class Queue(object):
    """I tasti del menu del video: l'episodio dopo sta nella coda di Kodi, subito dopo il video."""

    def __init__(self):
        self.playlist = xbmc.PlayList(xbmc.PLAYLIST_VIDEO)
        self.home = xbmcgui.Window(10000)
        self.added = False
        self.home.clearProperty(PRESSED)

    def add(self, label):
        li = xbmcgui.ListItem(label)
        li.setProperty('IsPlayable', 'true')
        position = self.playlist.getposition()
        self.playlist.add(URL, li, position + 1)
        self.added = True
        comune.log('next episode queued after position %d of %d' % (position, self.playlist.size()))

    def remove(self):
        if self.added:
            self.playlist.remove(URL)
            self.added = False

    def finish(self):
        self.remove()
        self.home.clearProperty(AVAILABLE)

    def pressed(self):
        """NEXT, PREVIOUS o ''."""
        return self.home.getProperty(PRESSED)

    def answer(self):
        """Schermo coperto: main.next_episode puo' lasciare che Kodi fermi il video."""
        self.home.clearProperty(PRESSED)


class ButtonWindow(xbmcgui.WindowXMLDialog):
    offer = None

    def onClick(self, control_id):
        self.offer.clicked = True

    def onAction(self, action):
        if action.getId() in ACTION_BACK:
            self.offer.dismissed = True


class Curtain(object):
    """Copre la home mentre un video si ferma e parte il successivo."""

    def __init__(self, text, heading='Prossimo episodio'):
        self.text, self.heading, self.win = text, heading, None

    def open(self):
        if self.win is not None:
            return
        self.win = xbmcgui.WindowXMLDialog('s4me-ponte-passaggio.xml', comune.addon_path(), 'Default', '1080i')
        self.win.setProperty('titolo', self.heading)
        self.win.setProperty('episodio', self.text)
        self.win.show()

    def close(self):
        if self.win is not None:
            comune.close_window(self.win)
            self.win = None


def seconds_before(target):
    """Quanto prima della fine compare il pulsante; 0: mai."""
    try:
        value = SECONDS[int(xbmcaddon.Addon(comune.BRIDGE_ID).getSetting('next_button') or 0)]
    except (ValueError, IndexError):
        value = None
    if value is None:
        return ANIME if target.animation else SERIES
    return value


class Offer(object):
    """La proposta dell'episodio dopo, per un video in corso."""

    def __init__(self, target, following, previous=None):
        self.target, self.previous = target, previous
        self.season, self.episode = following
        self.seconds = seconds_before(target)
        self.title = self.previous_title = ''
        self.thread = None
        self.available = None               # None: non si sa ancora
        self.win = None
        self.queue = Queue()
        if previous:
            self.queue.home.setProperty(AVAILABLE, '1')
        self.clicked = self.dismissed = False

    def _load(self):
        """Titolo e data dell'episodio. Senza risposta da TMDB ci si fida del numero di episodi."""
        known = (self.target.seasons.get(self.season) or {}).get('count') or 0
        available = self.episode <= known
        try:
            data = self._details(self.season, self.episode)
            self.title = data.get('name') or ''
            date = data.get('air_date') or ''
            available = bool(data) and bool(date) and date <= time.strftime('%Y-%m-%d')
        except Exception as e:
            comune.log('next episode: no answer from tmdb (%s)' % e)
        self.available = available
        if self.previous:
            try:
                self.previous_title = self._details(*self.previous).get('name') or ''
            except Exception as e:
                comune.log('previous episode: no answer from tmdb (%s)' % e)

    def _details(self, season, episode):
        return tmdb_dati.get('tv/%s/season/%s/episode/%s' % (self.target.tmdb_id, season, episode),
                             language='it-IT') or {}

    def update(self, position, total):
        """Un giro: mostra o nasconde il pulsante. True se l'utente l'ha premuto."""
        if self.clicked or self.queue.pressed():
            self.close()
            return True
        if total < SHORTEST:
            return False
        left = total - position
        if self.thread is None:
            self.thread = threading.Thread(target=self._load)
            self.thread.start()
        queue = self.available and left > LAST_SECONDS
        if queue and not self.queue.added:
            self.queue.add(self.label())
        elif self.queue.added and not queue:
            self.queue.remove()
        if left > self.seconds + 2:             # si e' tornati indietro: il pulsante servira' ancora
            self.dismissed = False
        wanted = self.available and left <= self.seconds and not self.dismissed
        if self.win is not None and not wanted:
            self.close()
        elif self.win is None and wanted and xbmc.getCondVisibility(FREE):
            self.show()
        return False

    def label(self):
        label = 'S%02dE%02d' % (self.season, self.episode)
        return label + (' · ' + self.title if self.title else '')

    def wanted(self):
        """Il titolo da aprire dopo che update() ha dato True."""
        if self.queue.pressed() == PREVIOUS:
            return self.target.at(*self.previous, episode_title=self.previous_title)
        return self.target.at(self.season, self.episode, self.title)

    def busy(self):
        """True quando l'utente puo' premere da un momento all'altro: si controlla piu' spesso."""
        return self.win is not None or xbmc.getCondVisibility('Window.IsVisible(videoosd)')

    def finish(self):
        self.close()
        self.queue.finish()

    def show(self):
        self.win = ButtonWindow('s4me-ponte-prossimo.xml', comune.addon_path(), 'Default', '1080i')
        self.win.offer = self
        self.win.setProperty('episodio', self.label())
        self.win.show()
        comune.log('next episode button: S%02dE%02d' % (self.season, self.episode))

    def close(self):
        if self.win is not None:
            comune.close_window(self.win)
            self.win = None
