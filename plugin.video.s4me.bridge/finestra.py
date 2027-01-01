# -*- coding: utf-8 -*-
"""Finestra di scelta della fonte che si riempie mentre la ricerca prosegue.

La finestra si apre subito, prima ancora di caricare Stream4Me, e resta aperta finche' il video
e' pronto: se la fonte scelta non funziona se ne prende un'altra senza ricominciare. Mentre si
sceglie, la prima fonte trovata si prepara gia' (riproduci.prepare).
La fonte parte da sola se e' quella usata l'ultima volta per lo stesso titolo (auto) o, se lo si
vuole, quando e' l'unica trovata (auto_single); Indietro ferma l'avvio e lascia scegliere.
"""
import queue
import threading
import time

import xbmc
import xbmcgui

import comune
import qualita

ACTION_BACK = (9, 10, 92, 110)      # parent dir, previous menu, back, stop... chiudono
ACTION_MENU = 117                   # OK tenuto premuto: qualita' del video


class FontiWindow(xbmcgui.WindowXMLDialog):
    picker = None

    def onInit(self):
        self.picker.ready = True

    def onClick(self, control_id):
        if control_id == 10:
            self.picker.clicked = self.getControl(10).getSelectedPosition()

    def onAction(self, action):
        if action.getId() in ACTION_BACK:
            self.picker.back = True
        elif action.getId() == ACTION_MENU:
            self.picker.menu = True


class _Job(object):
    """Preparazione di una fonte in un thread."""

    def __init__(self, function, *args):
        self.result = self.error = None
        self.done = threading.Event()
        threading.Thread(target=self._run, args=(function,) + args).start()

    def _run(self, function, *args):
        try:
            self.result = function(*args)
        except Exception as e:
            self.error = e
            if type(e).__name__ not in ('NotPlayable', 'Cancelled'):
                comune.log_error('prepare failed')
        self.done.set()


def count(sources):
    return '1 fonte' if len(sources) == 1 else '%d fonti' % len(sources)


class Picker(object):
    """Sceglie una fonte e la prepara.

    heading() -> titolo della finestra; prepare(fonte) -> riproduci.Ready (None: la finestra
    ritorna solo la fonte); choose_server(Ready) -> Ready quando la fonte ha piu' server.
    """

    def __init__(self, search, heading, manual_label, prepare=None, choose_server=None, auto=False, auto_single=False):
        self.search, self.heading, self.manual_label = search, heading, manual_label
        self.prepare, self.choose_server = prepare, choose_server
        self.use_last, self.use_single = auto, auto_single
        self.auto = bool(auto and search.target.memory.choice) or auto_single       # puo' partire da sola
        self.sources, self.jobs = [], {}
        self.broken = set()                 # posizioni delle fonti che non funzionano
        self.incoming = queue.Queue()
        self.ready, self.back, self.menu, self.clicked = False, False, False, None
        self.opening = None                 # posizione della fonte che si sta aprendo
        self.message = ''
        self.manual = False
        self.win = None

    # -- ciclo della finestra

    def run(self):
        """(fonte, Ready) scelti, 'manual' per la ricerca a mano, None se si chiude la finestra."""
        self.search.on_source = self.incoming.put
        self.search.lazy = self.use_last
        self.win = FontiWindow('s4me-ponte-fonti.xml', comune.addon_path(), 'Default', '1080i')
        self.win.picker = self
        self.started = time.time()
        self.elapsed = None
        self.search.start()
        self.win.show()
        monitor = xbmc.Monitor()
        result = None
        shown = {}
        try:
            while not monitor.abortRequested():
                if self.ready:
                    self._collect()
                    outcome = self._step()
                    if outcome is not None:
                        result = outcome or None
                        break
                    for control, text in ((1, self.heading()), (2, self.status())):
                        if shown.get(control) != text:
                            self.win.getControl(control).setLabel(text)
                            shown[control] = text
                xbmc.sleep(50)
        finally:
            comune.close_window(self.win)
            self.win = None
            self.search.cancel.set()
        return result

    def _step(self):
        """Un giro: None per continuare, False per chiudere, altrimenti il risultato."""
        if self.back:
            self.back = False
            if self.auto and (self.opening is not None or not self.search.finished):
                self.stop_auto()            # primo Indietro: niente avvio automatico, si sceglie
                return None
            return False
        if self.menu:
            self.menu = False
            if self.prepare:
                self.choose_quality()
            return None
        if self.clicked is not None:
            position, self.clicked = self.clicked, None
            if position >= len(self.sources):
                if position > len(self.sources):
                    self.menu = True
                    return None
                return 'manual' if self.manual else None
            self.auto = False
            self.search.resume.set()
            if self.prepare is None:
                return self.sources[position], None
            self.open(position)
        if self.opening is None and self.auto:
            position = self.automatic()
            if position is not None:
                comune.log('automatic choice: %s %s' % (self.sources[position].channel, self.sources[position].lang))
                self.open(position)
        if self.opening is not None:
            job = self.jobs[self.opening]
            if job.done.is_set():
                position, self.opening = self.opening, None
                source = self.sources[position]
                if job.result is not None and job.result.servers:
                    self.jobs[position] = _Job(self.choose_server, job.result)
                    self.opening = position
                    return None
                if job.result is not None:
                    return source, job.result
                self.jobs.pop(position)
                self.failed(position, job.error)
        return None

    def stop_auto(self):
        self.auto = False
        self.opening = None
        self.message = ''
        self.search.resume.set()

    def choose_quality(self):
        if self.auto:
            self.stop_auto()
        qualita.choose()
        if self.manual:
            self.win.getControl(10).getListItem(len(self.sources) + 1).setLabel(self.quality_label())

    @staticmethod
    def quality_label():
        return 'Qualità del video: %s' % qualita.name()

    def automatic(self):
        ready = [n for n, s in enumerate(self.sources) if not s.needs_choice and n not in self.broken]
        choice = self.search.target.memory.choice
        if choice and self.use_last:
            for n in ready:
                if [self.sources[n].channel, self.sources[n].lang] == choice[:2]:
                    return n
        if self.use_single and self.search.finished and self.incoming.empty() \
                and len(self.sources) - len(self.broken) == 1 and ready:
            return ready[0]
        return None

    # -- fonti

    def _collect(self):
        while True:
            try:
                src = self.incoming.get_nowait()
            except queue.Empty:
                break
            name, thumb = comune.channel_info(src.channel)
            self._add(name, ' · '.join(x for x in (src.lang, src.detail) if x), thumb)
            self.sources.append(src)
            if len(self.sources) == 1:
                self.win.setFocusId(10)
                if self.prepare and not src.needs_choice:
                    self.jobs[0] = _Job(self.prepare, src)      # intanto che si sceglie
        if self.search.finished and not self.manual and self.incoming.empty():
            self._add(self.manual_label, 'Apre la ricerca di Stream4Me', 'DefaultAddonsSearch.png')
            if self.prepare:
                self._add(self.quality_label(), 'Vale per tutti i titoli; si apre anche tenendo premuto OK su una fonte',
                          'DefaultAddonVideo.png')
            self.manual = True
            if not self.sources:
                self.win.setFocusId(10)

    def _add(self, label, label2, thumb):
        li = xbmcgui.ListItem(label, label2)
        li.setArt({'icon': thumb or '', 'thumb': thumb or ''})
        self.win.getControl(10).addItem(li)

    def open(self, position):
        if position not in self.jobs:
            self.jobs[position] = _Job(self.prepare, self.sources[position])
        self.opening = position
        self.message = ''

    def failed(self, position, error):
        """La fonte non si apre: si segna e si resta nella finestra. Se era partita da sola si cerca
        ancora: sul sito il video puo' avere solo cambiato indirizzo."""
        source = self.sources[position]
        self.search.resume.set()
        if type(error).__name__ == 'Cancelled':
            self.auto = False
            return
        self.broken.add(position)
        self.win.getControl(10).getListItem(position).setLabel2('Non funziona')
        if self.win.getControl(10).getSelectedPosition() == position and position + 1 < len(self.sources):
            self.win.getControl(10).selectItem(position + 1)
        name = comune.channel_info(source.channel)[0]
        comune.log('%s not playable: %s' % (source.channel, error))
        self.message = '%s non funziona: scegli un\'altra fonte' % name
        memory = self.search.target.memory
        if memory.choice and memory.choice[0] == source.channel:
            memory.data.pop('episodi', None)        # indirizzi non piu' validi: si cercano di nuovo
            memory.dirty = True

    def status(self):
        search = self.search
        if self.opening is not None:
            source = self.sources[self.opening]
            text = 'Apro %s' % comune.channel_info(source.channel)[0]
            if source.lang:
                text += ' · ' + source.lang
            return text + ('…   (Indietro per scegliere un\'altra fonte)' if self.auto else '…')
        if self.message and not (self.auto and not search.finished):
            return self.message
        if search.finished:
            if self.elapsed is None:
                self.elapsed = time.time() - self.started
            return 'Ricerca completata in %d s · %s' % (self.elapsed, count(self.sources))
        if search.channels:
            return 'Cerco su %d siti… %d completati · %s' % (
                len(search.channels), search.done_channels, count(self.sources))
        return 'Preparo la ricerca…'
