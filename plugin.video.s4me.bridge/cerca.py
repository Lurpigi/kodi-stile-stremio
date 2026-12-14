# -*- coding: utf-8 -*-
"""Pagina di ricerca: tastiera a sinistra, a destra i titoli che cambiano mentre si scrive.

Finche' non si scrive niente a destra ci sono i titoli aperti di recente (cronologia.py); il
menu contestuale (OK tenuto premuto) ne toglie uno o li cancella tutti.

E' una finestra normale, non una finestra di dialogo: il video e le altre finestre del ponte ci
si aprono sopra, e con Indietro si ritrova la ricerca com'era. Ogni titolo si apre in un processo
a parte, come dalla home. Le richieste a TMDB le fa un thread, quando si smette di premere tasti.
"""
import math
import threading

import xbmc
import xbmcgui

import comune
import cronologia
import fonti
import righe
import tmdb_dati

ACTION_BACK = (9, 10, 92, 110)
ACTION_MENU = 117
KEYS, KODI_KEYBOARD, CLEAR, GRID = 30, 40, 41, 50
SPECIAL, KEY = 200, 300     # primo tasto speciale e prima lettera (tools/genera_tastiera.py)
LETTERS = 'abcdefghijklmnopqrstuvwxyz1234567890'
PAUSE = 0.35                # secondi senza premere tasti, prima di cercare
MIN_TEXT = 2
PAGES = 2


class SearchWindow(xbmcgui.WindowXML):
    page = None

    def onInit(self):
        self.page.on_init()

    def onClick(self, control_id):
        self.page.on_click(control_id)

    def onAction(self, action):
        if action.getId() in ACTION_BACK:
            self.page.on_back()
        elif action.getId() == ACTION_MENU and self.getFocusId() == GRID:
            self.page.on_menu()


class Page(object):
    def __init__(self):
        self.text = ''
        self.items = []                     # titoli nella griglia
        self.known = {}                     # testo -> titoli gia' chiesti
        self.history = True                 # la griglia mostra la cronologia
        self.changed = threading.Condition()
        self.closed = False
        self.drawing = threading.RLock()
        self.position = None                # titolo da rimettere a fuoco quando si torna qui
        self.win = SearchWindow('s4me-ponte-cerca.xml', comune.addon_path(), 'Default', '1080i')
        self.win.page = self

    def run(self):
        worker = threading.Thread(target=self.work)
        worker.start()
        try:
            self.win.doModal()
        finally:
            with self.changed:
                self.closed = True
                self.changed.notify()
            worker.join(15)
            comune.close_window(self.win)

    # ------------------------------------------------------------ eventi

    def on_init(self):
        """Anche al ritorno da un video: Kodi ha svuotato la finestra."""
        with self.drawing:
            self.show_text()
            if self.history:
                self.show_history()
            else:
                self.draw(self.items)
            back_to = self.position
            if back_to is not None and back_to < len(self.items):
                self.win.getControl(GRID).selectItem(back_to)
                self.win.setFocusId(GRID)
            else:
                self.win.setFocusId(KEYS)

    def on_click(self, control_id):
        if KEY <= control_id < KEY + len(LETTERS):
            self.write(self.text + LETTERS[control_id - KEY])
        elif SPECIAL <= control_id < SPECIAL + 3:
            self.write((self.text + ' ', self.text[:-1], '')[control_id - SPECIAL])
        elif control_id == KODI_KEYBOARD:
            text = xbmcgui.Dialog().input('Cerca un film o una serie', self.text, xbmcgui.INPUT_ALPHANUM)
            if text.strip():
                self.write(text)
        elif control_id == CLEAR:
            self.clear_history()
        elif control_id == GRID:
            item = self.selected()
            if item:
                self.open(item)

    def on_back(self):
        if self.win.getFocusId() == GRID:
            self.win.setFocusId(KEYS)
        else:
            self.win.close()

    def on_menu(self):
        item = self.selected()
        if not item:
            return
        movie = item['type'] == 'movie'
        choices = [('open', 'Apri' if movie else 'Apri la scheda della serie')]
        if movie:
            choices.append(('ask', 'Scegli un\'altra fonte'))
        if comune.setting('show_library'):
            choices.append(('library', 'Aggiungi alla libreria di Stream4Me'))
        if self.history:
            choices += [('forget', 'Togli dai titoli recenti'), ('clear', 'Cancella tutti i titoli recenti')]
        n = xbmcgui.Dialog().contextmenu([label for _, label in choices])
        if n < 0:
            return
        action = choices[n][0]
        if action in ('open', 'ask'):
            self.open(item, '&scegli=1' if action == 'ask' else '')
        elif action == 'library':
            xbmc.executebuiltin('RunPlugin(%s)' % righe.bridge_url(mode='aggiungi', type=item['type'], tmdb=item['tmdb'],
                                                             title=item['title'], year=item['year']))
        elif action == 'forget':
            cronologia.remove(item['type'], item['tmdb'])
            self.show_history(self.win.getControl(GRID).getSelectedPosition())
        else:
            self.clear_history()

    # ------------------------------------------------------------ azioni

    def selected(self):
        n = self.win.getControl(GRID).getSelectedPosition()
        return self.items[n] if 0 <= n < len(self.items) else None

    def open(self, item, extra=''):
        self.position = self.win.getControl(GRID).getSelectedPosition()
        if item['type'] == 'movie':
            url = righe.movie_url(item['tmdb'], item['title'], item['year'])
        else:
            url = righe.show_url(item['tmdb'], item['title'])
        xbmc.executebuiltin('RunPlugin("%s%s")' % (url, extra))

    def clear_history(self):
        if xbmcgui.Dialog().yesno('Titoli recenti', 'Cancello tutti i titoli aperti di recente?'):
            cronologia.clear()
            self.win.setFocusId(KEYS)
            self.show_history()

    def write(self, text):
        with self.changed:
            self.text = text.lstrip()
            self.position = None
            self.changed.notify()
        self.show_text()

    # ------------------------------------------------------------ ricerca (thread)

    def work(self):
        monitor = xbmc.Monitor()
        shown = ''
        while True:
            with self.changed:
                while not self.closed and self.text.strip() == shown:
                    self.changed.wait(1)
                    if monitor.abortRequested():
                        return
                while not self.closed and len(self.text.strip()) >= MIN_TEXT and self.changed.wait(PAUSE):
                    pass                    # si sta ancora scrivendo
                if self.closed:
                    return
                shown = self.text.strip()
            try:
                if len(shown) < MIN_TEXT:
                    if not self.history:
                        self.show_history()
                else:
                    self.search(shown)
            except Exception:
                comune.log_error('search failed')
                self.win.setProperty('titolo', 'TMDB non risponde: riprova')

    def current(self, text):
        return not self.closed and self.text.strip() == text

    def search(self, text):
        if text in self.known:
            self.show_results(text, self.known[text])
            return
        items = []
        for page in range(1, PAGES + 1):
            params = {'query': text, 'language': 'it-IT', 'page': page}
            movies, shows = tmdb_dati.together(('search/movie', params), ('search/tv', params))
            if not self.current(text):
                return
            if page == 1 and not movies and not shows:
                raise IOError('no answer from TMDB')
            new = rank(movies, shows, text)
            items = items + new
            if page == 1:
                self.show_results(text, items)
            elif new:
                with self.drawing:
                    if not self.history and self.current(text):
                        self.items = items
                        self.win.getControl(GRID).addItems([listitem(i) for i in new])
            if page >= max(a.get('total_pages') or 1 for a in (movies, shows)):
                break
        self.known[text] = items
        comune.log('search "%s": %d titles' % (text, len(items)))

    # ------------------------------------------------------------ disegno

    def show_text(self):
        self.win.setProperty('testo', self.text.replace(' ', ' '))

    def show_results(self, text, items):
        with self.drawing:
            if not self.current(text):
                return
            self.history = False
            self.win.setProperty('cronologia', '')
            self.win.setProperty('titolo', 'Risultati per "%s"' % text if items else 'Nessun titolo per "%s"' % text)
            self.draw(items)

    def show_history(self, position=0):
        with self.drawing:
            self.history = True
            items = cronologia.entries()
            self.win.setProperty('cronologia', 'true' if items else '')
            self.win.setProperty('titolo', 'Aperti di recente' if items else
                                 'Scrivi un titolo: i risultati compaiono qui mentre scrivi')
            self.draw(items)
            if items and position:
                self.win.getControl(GRID).selectItem(min(position, len(items) - 1))
            elif not items and self.win.getFocusId() == GRID:
                self.win.setFocusId(KEYS)

    def draw(self, items):
        self.items = items
        grid = self.win.getControl(GRID)
        grid.reset()
        grid.addItems([listitem(i) for i in items])


def rank(movies, shows, text):
    """Film e serie di due risposte di TMDB in un solo elenco: prima i piu' noti, con un vantaggio
    a chi comincia con il testo scritto; in fondo quelli senza locandina o con il titolo in caratteri
    che la skin non sa scrivere (giapponese, cinese...).

    L'ordine di TMDB premia i titoli identici al testo: scrivendo "orb" o "dun" i primi dieci
    erano cortometraggi sconosciuti. La sua ricerca unica (search/multi), poi, non trova le parole
    scritte a meta'; le due separate si'.
    """
    wanted = fonti.norm(text)
    found = []
    for kind, answer in (('movie', movies), ('tv', shows)):
        name, date = ('title', 'release_date') if kind == 'movie' else ('name', 'first_air_date')
        for r in answer.get('results') or []:
            title = r.get(name) or r.get('original_' + name)
            if not title:
                continue
            likeness = max(_likeness(fonti.norm(t), wanted) for t in (title, r.get('original_' + name)))
            score = likeness + 0.6 * math.log1p(r.get('vote_count') or 0) + math.log1p(r.get('popularity') or 0)
            poster = tmdb_dati.image(r.get('poster_path'), 'w185')
            found.append((bool(poster and fonti.norm(title)), score, {
                'type': kind, 'tmdb': str(r['id']), 'title': title, 'year': (r.get(date) or '')[:4], 'poster': poster}))
    found.sort(key=lambda f: f[:2], reverse=True)
    return [f[2] for f in found]


def _likeness(title, wanted):
    if title == wanted:
        return 2.7
    if title.startswith(wanted):
        return 1.8
    return 1.3 if ' ' + wanted in title else 0


def listitem(item):
    title = item['title'] if fonti.norm(item['title']) else 'Senza titolo italiano'
    li = xbmcgui.ListItem(title, ' · '.join(x for x in (
        'Film' if item['type'] == 'movie' else 'Serie', item.get('year')) if x), offscreen=True)
    li.setArt({'poster': (item.get('poster') or '').replace('/w342/', '/w185/')})
    return li


def run():
    Page().run()
