# -*- coding: utf-8 -*-
"""Scheda unica della serie: stagioni ed episodi nella stessa finestra (mode=serie).

Con le liste di TMDb Helper servivano due cartelle (stagioni, episodi), ognuna con la sua attesa.
Qui tutto arriva con una richiesta a TMDB e si ricorda per la volta dopo; mentre si sceglie
l'episodio il ponte cerca gia' la serie sui siti, quindi la ricerca dopo il clic e' breve.

  - la scheda si apre sull'episodio da vedere (memoria.last, o il primo non visto su Trakt);
  - i segni di visto vengono da TMDb Helper, che li tiene allineati a Trakt;
  - finito un episodio si torna alla scheda, sul successivo.
"""
import threading
import time

import xbmc
import xbmcgui

import avvio
import comune
import cronologia
import fonti
import memoria
import tmdb_dati
from comune import log, log_error

CARD_FRESH = 24 * 3600
ACTION_BACK = (9, 10, 92, 110)
ACTION_MENU = 117
SEASONS, EPISODES = 20, 10
DWELL = 0.35                    # una stagione si carica quando ci si ferma sopra


class CardWindow(xbmcgui.WindowXMLDialog):
    card = None

    def onInit(self):
        self.card.ready = True

    def onClick(self, control_id):
        self.card.events.append(('click', control_id))

    def onAction(self, action):
        if action.getId() in ACTION_BACK:
            self.card.events.append(('back', 0))
        elif action.getId() == ACTION_MENU:
            self.card.events.append(('menu', self.getFocusId()))


class Card(object):
    """I dati della serie, e la finestra che li mostra."""

    def __init__(self, tmdb, title='', season=None, episode=None):
        self.target = fonti.Target('tv', tmdb, season, episode, title)
        self.store = memoria.Memory('scheda', tmdb)
        self.wanted = [season, episode] if season is not None else self.target.memory.last
        self.info = None                    # dati della serie
        self.seasons = {}                   # numero -> [episodi]
        self.watched = {}                   # numero -> set(episodi visti)
        self.season = None
        self.error = False
        self.sites = fonti.Sites(self.target)
        self.s4me = threading.Event()       # Stream4Me caricato
        self.lock = threading.Lock()
        self.loading = set()
        self.preloaded = set()
        self.closing = False
        self.threads = []
        self.win = None
        self.ready = False
        self.events = []
        self.drawn = None                   # (stagione, versione) mostrata
        self.version = 0

    def background(self, function, *args):
        def run():
            try:
                function(*args)
            except Exception:
                log_error('card: %s failed' % function.__name__)
        t = threading.Thread(target=run)
        t.start()
        self.threads.append(t)

    # ------------------------------------------------------------ dati

    def load(self):
        started = time.time()
        season = (self.wanted or [1])[0]
        info = self.store.get('serie', 'info', CARD_FRESH)
        episodes = self.store.get('stagioni', str(season), CARD_FRESH)
        if info and episodes:
            self.target.season = season
            self.target.load()
            source = 'memory'
        else:
            source = 'tmdb'
            self.target.season = season
            self.target.load(fresh=True)
            data = self.target.details
            if not data:
                self.error = True
                return
            info = self._read_info(data)
            self.store.put('serie', 'info', info)
            answer = (data.get('season/%s' % season) or {}).get('episodes')
            if not answer and info['seasons']:          # la serie non ha quella stagione
                season = info['seasons'][0]['number']
                answer = tmdb_dati.get('tv/%s/season/%s' % (self.target.tmdb_id, season),
                                       language='it-IT').get('episodes')
            episodes = self._keep(season, answer)
        self.target.season = season
        with self.lock:
            self.info = info
            self.seasons[season] = episodes
            self.season = season
            self.version += 1
        log('card %s "%s": season %s, %d episodes, from %s in %.1fs' % (
            self.target.tmdb_id, info['title'], season, len(episodes), source, time.time() - started))
        self.background(self.load_watched, season)
        self.store.save()
        self.target.memory.save()
        cronologia.add('tv', self.target.tmdb_id, info['title'], self.target.year, info['poster'])

    def _read_info(self, data):
        seasons = [{'number': s['season_number'], 'name': s.get('name') or '', 'count': s.get('episode_count') or 0}
                   for s in data.get('seasons') or [] if s.get('episode_count')]
        seasons.sort(key=lambda s: (s['number'] == 0, s['number']))         # gli speciali in fondo
        facts = [str(self.target.year or ''), ', '.join(g['name'] for g in (data.get('genres') or [])[:3])]
        if data.get('vote_average'):
            facts.append('Voto %.1f' % data['vote_average'])
        return {'title': self.target.title, 'plot': data.get('overview') or '',
                'facts': '  ·  '.join(x for x in facts if x),
                'poster': tmdb_dati.image(data.get('poster_path'), 'w342'),
                'fanart': tmdb_dati.image(data.get('backdrop_path'), 'w1280'), 'seasons': seasons}

    def _keep(self, season, answer):
        episodes = [{'number': e['episode_number'], 'title': e.get('name') or 'Episodio %s' % e['episode_number'],
                     'plot': e.get('overview') or '', 'date': e.get('air_date') or '',
                     'runtime': e.get('runtime') or 0, 'still': tmdb_dati.image(e.get('still_path'), 'w300')}
                    for e in answer or []]
        if episodes:
            self.store.put('stagioni', str(season), episodes)
            self.target.learn_titles(season, {e['number']: e['title'] for e in episodes})
        return episodes

    def load_season(self, season):
        with self.lock:
            if season in self.loading:
                return
            self.loading.add(season)
        try:
            episodes = self.store.get('stagioni', str(season), CARD_FRESH)
            if episodes is None:
                episodes = self._keep(season, tmdb_dati.get('tv/%s/season/%s' % (self.target.tmdb_id, season),
                                                            language='it-IT').get('episodes'))
                self.store.save()
            with self.lock:
                self.seasons[season] = episodes
                self.version += 1
        finally:
            with self.lock:
                self.loading.discard(season)
        self.load_watched(season)

    def load_watched(self, season):
        """Episodi visti secondo Trakt: prima quelli ricordati, poi quelli aggiornati."""
        known = self.store.get('visti', str(season), 365 * 24 * 3600)
        if known is not None:
            self.set_watched(season, known)
        import righe
        files = righe.tmdbh_directory({'info': 'episodes', 'tmdb_type': 'tv', 'tmdb_id': self.target.tmdb_id,
                                       'season': season})
        if files is None:
            return
        seen = sorted(f['episode'] for f in files if f.get('playcount') and f.get('episode'))
        self.store.put('visti', str(season), seen)
        self.store.save()
        self.set_watched(season, seen)

    def set_watched(self, season, seen):
        with self.lock:
            if self.watched.get(season) != set(seen):
                self.watched[season] = set(seen)
                self.version += 1

    def preload(self, season):
        """Cerca la serie sui siti mentre l'utente sceglie l'episodio."""
        avvio.load()
        self.s4me.set()
        if self.closing:
            return
        started = time.time()
        self.sites.preload(season)
        self.target.memory.save()
        log('card: sites ready for season %s in %.1fs' % (season, time.time() - started))

    # ------------------------------------------------------------ finestra

    def open(self):
        self.ready, self.events, self.drawn, self.closing = False, [], None, False
        self.win = CardWindow('s4me-ponte-serie.xml', comune.addon_path(), 'Default', '1080i')
        self.win.card = self
        self.win.setProperty('titolo', self.target.title)
        self.win.show()

    def close(self):
        if self.win is not None:
            comune.close_window(self.win)
            self.win = None

    def choose(self):
        """Aspetta una scelta: ('play'|'ask', stagione, episodio), ('library',) o None se si esce."""
        monitor = xbmc.Monitor()
        shown_info = False
        moved = None
        while not monitor.abortRequested():
            xbmc.sleep(50)
            if not self.ready:
                continue
            if self.error:
                comune.notify('Serie non trovata su TMDB')
                return None
            if self.info and not shown_info:
                self.draw_info()
                shown_info = True
            if not shown_info:
                if any(kind == 'back' for kind, _ in self.events):
                    return None
                continue
            self.draw_episodes()
            position = self.win.getControl(SEASONS).getSelectedPosition()
            if 0 <= position < len(self.info['seasons']):
                number = self.info['seasons'][position]['number']
                if number != self.season:
                    if moved is None or moved[0] != number:
                        moved = (number, time.time())
                    elif time.time() - moved[1] > DWELL:
                        self.select_season(number)
                        moved = None
                else:
                    moved = None
            while self.events:
                kind, control = self.events.pop(0)
                if kind == 'back':
                    return None
                if control == SEASONS and kind == 'click':
                    if number != self.season:
                        self.select_season(number)
                    self.draw_episodes()
                    if self.seasons.get(self.season):
                        self.win.setFocusId(EPISODES)
                elif control == EPISODES:
                    answer = self.on_episode(kind)
                    if answer:
                        return answer
        return None

    def on_episode(self, kind):
        episodes = self.seasons.get(self.season) or []
        position = self.win.getControl(EPISODES).getSelectedPosition()
        if not 0 <= position < len(episodes):
            return None
        number = episodes[position]['number']
        if kind == 'click':
            return 'play', self.season, number
        choices = [('ask', 'Scegli un\'altra fonte')]
        if comune.setting('show_library'):
            choices.append(('library', 'Aggiungi alla libreria di Stream4Me'))
        n = xbmcgui.Dialog().contextmenu([label for _, label in choices])
        return (choices[n][0], self.season, number) if n >= 0 else None

    def select_season(self, number):
        self.season = number
        self.drawn = None
        if number in self.seasons:
            self.version += 1
        else:
            self.background(self.load_season, number)
        self.start_preload(number)

    def start_preload(self, season, episode=None):
        """Non serve se l'episodio da vedere e' gia' in memoria sulla fonte di sempre."""
        memory = self.target.memory
        if season in self.preloaded:
            return
        if episode and memory.choice:
            key = '%s:%s|%s|%s' % (season, episode, memory.choice[0], memory.choice[1])
            if memory.get('episodi', key, memoria.EPISODES_FRESH):
                return
        self.preloaded.add(season)
        self.background(self.preload, season)

    def draw_info(self):
        info, win = self.info, self.win
        for key in ('title', 'plot', 'facts', 'poster', 'fanart'):
            win.setProperty({'title': 'titolo', 'plot': 'trama', 'facts': 'dati'}.get(key, key), info[key])
        rows = []
        for s in info['seasons']:
            rows.append(xbmcgui.ListItem(s['name'] or 'Stagione %s' % s['number'], '%d episodi' % s['count'],
                                         offscreen=True))
        control = win.getControl(SEASONS)
        control.reset()
        control.addItems(rows)
        numbers = [s['number'] for s in info['seasons']]
        if self.season in numbers:
            control.selectItem(numbers.index(self.season))
        if self.wanted and self.wanted[0] == self.season:
            self.start_preload(self.season, self.wanted[1])
        else:
            self.start_preload(self.season)

    def draw_episodes(self):
        with self.lock:
            state = (self.season, self.version)
            episodes = self.seasons.get(self.season)
            seen = self.watched.get(self.season) or set()
        if self.drawn == state:
            return
        first_time = self.drawn is None or self.drawn[0] != self.season
        control = self.win.getControl(EPISODES)
        if episodes is None:
            control.reset()
            self.win.setProperty('stato', 'Carico gli episodi…')
            self.drawn = state
            return
        self.drawn = state
        self.win.setProperty('stato', '' if episodes else 'Nessun episodio')
        if first_time or control.size() != len(episodes):
            today = time.strftime('%Y-%m-%d')
            rows = []
            for e in episodes:
                facts = [e['date'][8:10] + '/' + e['date'][5:7] + '/' + e['date'][:4] if len(e['date']) == 10 else '',
                         '%d min' % e['runtime'] if e['runtime'] else '']
                li = xbmcgui.ListItem('%d. %s' % (e['number'], e['title']), '  ·  '.join(x for x in facts if x),
                                      offscreen=True)
                li.setArt({'thumb': e['still'] or self.info['fanart']})
                li.setProperty('trama', e['plot'])
                if not e['date'] or e['date'] > today:
                    li.setProperty('futuro', 'true')
                rows.append(li)
            control.reset()
            control.addItems(rows)
            self.place(control, episodes, seen)
            if first_time and self.win.getFocusId() != SEASONS and episodes:
                self.win.setFocusId(EPISODES)
        elif not self.touched(control, episodes):
            self.place(control, episodes, seen)     # segni di Trakt arrivati dopo: primo non visto
        for n, e in enumerate(episodes):
            control.getListItem(n).setProperty('visto', 'true' if e['number'] in seen else '')

    def place(self, control, episodes, seen):
        """Mette a fuoco l'episodio da vedere."""
        numbers = [e['number'] for e in episodes]
        position = 0
        if self.wanted and self.wanted[0] == self.season and self.wanted[1] in numbers:
            position = numbers.index(self.wanted[1])
        elif seen:
            position = next((n for n, number in enumerate(numbers) if number not in seen), 0)
        self.placed = position
        control.selectItem(position)

    def touched(self, control, episodes):
        return control.getSelectedPosition() != self.placed or bool(self.wanted)

    # ------------------------------------------------------------ riproduzione

    def play(self, season, episode, ask):
        """True se si torna alla scheda, False se si esce."""
        data = next((e for e in self.seasons[season] if e['number'] == episode), {})
        target = self.target.at(season, episode, data.get('title', ''))
        self.closing = True
        outcome = avvio.choose_and_play(target, sites=self.sites, always_ask=ask, before=self.close)
        self.closing = False
        if outcome == 'manual':
            self.close()
            return 'manual'
        if not outcome:
            return True
        self.close()
        followed = avvio.follow(target, self.sites)
        if followed is None:
            return False                        # nel frattempo e' partito un altro video
        last = self.target.memory.last
        for number, watched in followed:
            if last and last != [number, watched]:
                seen = self.watched.get(number, set()) | {watched}
                self.store.put('visti', str(number), sorted(seen))
                self.set_watched(number, seen)
        self.store.save()
        self.wanted = last or followed[-1]
        return True


def run(params):
    """Apre la scheda. Ritorna il titolo da cercare a mano in Stream4Me, se l'utente l'ha chiesto."""
    card = Card(params['tmdb'], params.get('title', ''), fonti.to_int(params.get('season')),
                fonti.to_int(params.get('episode')))
    card.background(card.load)
    again = True
    try:
        while again is True:
            if card.win is None:
                card.open()
                if card.info:                   # si torna da un episodio: stagione di quello da vedere
                    wanted = card.wanted[0] if card.wanted else card.season
                    if wanted != card.season and any(s['number'] == wanted for s in card.info['seasons']):
                        card.season = wanted
                        if wanted not in card.seasons:
                            card.background(card.load_season, wanted)
            choice = card.choose()
            if choice is None:
                break
            if choice[0] == 'library':
                xbmc.executebuiltin('RunPlugin(%s?mode=aggiungi&type=tv&tmdb=%s)' % (comune.BRIDGE, card.target.tmdb_id))
                break
            again = card.play(choice[1], choice[2], ask=choice[0] == 'ask')
    finally:
        card.close()
        card.closing = True
        card.sites.cancel.set()
        for t in card.threads:
            t.join(20)
        card.target.memory.save()
    if again == 'manual':
        return card.target.query
    return None
