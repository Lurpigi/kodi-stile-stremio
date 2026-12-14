# -*- coding: utf-8 -*-
"""Ricerca delle fonti su tutti i siti di Stream4Me, in parallelo e progressiva.

Rispetto alla ricerca globale di S4Me (specials/search.channel_search):
- non chiede a TMDB i dati di ogni singolo risultato (centinaia di richieste);
  i risultati si riconoscono confrontando i titoli con quelli noti a TMDB
  (italiano, originale, titoli alternativi e nomi delle stagioni), letti una
  volta sola all'inizio e poi ricordati (memoria.py);
- ogni fonte trovata viene consegnata subito (callback), senza aspettare i siti lenti;
- per le serie risolve gia' l'episodio richiesto, anche quando un sito anime divide
  una stagione TMDB in piu' "serie" (es. "Stone Ocean Parte 2");
- i siti di anime si cercano anche col titolo inglese o romaji, e si saltano se la serie
  non e' di animazione;
- quello che si trova si ricorda: la volta dopo la serie si apre direttamente sul sito.

Target: il titolo richiesto. Sites: i siti e i loro risultati per quel titolo, in comune tra
piu' ricerche (la scheda della serie li prepara prima che si scelga l'episodio).
Search: la ricerca di un film o di un episodio preciso.
"""
import hashlib
import os
import re
import threading
import time
import unicodedata
from concurrent import futures

import memoria
import tmdb_dati
import veloce
from comune import data_file, log, log_error, read_json, write_json

LANG_ITA, LANG_SUB = 'ITA', 'Sub-ITA'
_GENERIC_SEASON = re.compile(r'^(stagione|season|serie|series|speciali|specials?|parte|part|episodi|episodes)\b')
_STOP = {'and', 'the', 'il', 'la', 'le', 'lo', 'gli', 'una', 'uno', 'serie', 'film', 'anime'}
_EXTRA = re.compile(r'\b(ova|oav|movie|film|special|speciale|recap|live action|spin off)\b')


def norm(text):
    """Titolo semplificato per i confronti: minuscolo, senza accenti, tag e punteggiatura."""
    text = re.sub(r'\[/?(?:B|I|COLOR[^\]]*)\]', ' ', text or '')
    text = unicodedata.normalize('NFKD', text).encode('ascii', 'ignore').decode('ascii')
    text = text.lower().replace('&', ' and ')
    text = re.sub(r"[’'`]", '', text)
    text = re.sub(r'[^a-z0-9]+', ' ', text)
    return ' '.join(text.split())


def to_int(value):
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def clean_title(it):
    title = re.sub(r'\[/?(?:B|I|COLOR[^\]]*)\]', '', it.title or '')
    title = re.sub(r'\s*\[%s\]\s*$' % re.escape(it.channel or ''), '', title)
    return re.sub(r'\s+', ' ', title).strip()


def ep_number(it):
    """Numero dell'episodio: dai metadati, altrimenti dal titolo ("Episodio 5", "1x05", "05 - ...")."""
    n = to_int(it.infoLabels.get('episode'))
    if n is not None and n > 0:
        return n
    title = clean_title(it)
    m = (re.search(r'(?i)\b(?:episodio|episode|ep)\.?\s*(\d+)', title)
         or re.search(r'\b\d+x(\d+)\b', title)
         or re.match(r'\s*(\d+)\b', title))
    return int(m.group(1)) if m else None


def item_language(it):
    lang = (it.contentLanguage or '').strip()
    raw = (it.title or '') + ' ' + (it.fulltitle or '')
    if not lang:
        if re.search(r'(?i)sub[\s\-_]*ita', raw):
            lang = LANG_SUB
        elif re.search(r'(?i)[\(\[]\s*ita\s*[\)\]]', raw):
            lang = LANG_ITA
    if lang.upper().startswith('SUB'):
        return LANG_SUB
    return LANG_ITA if lang.upper().startswith('ITA') else lang


# ---------------------------------------------------------------- dati TMDB

class Target(object):
    """Il titolo richiesto, con tutti i nomi con cui un sito potrebbe chiamarlo."""

    def __init__(self, kind, tmdb_id, season=None, episode=None, title='', year=None):
        self.kind = kind                      # 'movie' o 'tv'
        self.tmdb_id = str(tmdb_id)
        self.season, self.episode = season, episode
        self.title, self.year = title, to_int(year)
        self.names = set()
        self.other_titles = []                # titoli con cui cercare, oltre a quello italiano
        self.animation = None                 # None: non si sa
        self.seasons = {}                     # numero -> {'names': set, 'count': int}
        self.episode_title = ''
        self.poster = ''                      # indirizzo della locandina
        self.details = {}                     # risposta di TMDB, solo se appena chiesta
        self.memory = memoria.Memory(kind, tmdb_id)

    def at(self, season, episode, episode_title=''):
        """Lo stesso titolo, per un altro episodio."""
        other = Target.__new__(Target)
        other.__dict__.update(self.__dict__)
        other.season, other.episode, other.episode_title = season, episode, episode_title
        return other

    def load(self, fresh=False):
        """Nomi e stagioni: dalla memoria, altrimenti da TMDB (due richieste insieme).

        fresh: sempre da TMDB (la scheda della serie usa anche il resto della risposta, details).
        """
        known = None if fresh else self.memory.get('nomi', 'v1', memoria.NAMES_FRESH)
        if known and self._season_known(known):
            self._restore(known)
            self.episode_title = (known.get('episodes') or {}).get('%s:%s' % (self.season, self.episode), '')
            source = 'memory'
        else:
            self._load_from_tmdb()
            source = 'tmdb'
        if not self.names and self.title:     # TMDB non raggiungibile: si prosegue col titolo ricevuto
            self.names.add(norm(self.title))
        log('target %s %s "%s" (%s) from %s, names=%s seasons=%s' % (
            self.kind, self.tmdb_id, self.title, self.year, source, sorted(self.names),
            {k: sorted(v['names']) for k, v in self.seasons.items()}))

    def learn_titles(self, season, titles):
        """Titoli degli episodi letti dalla scheda della serie: {numero: titolo}."""
        known = self.memory.get('nomi', 'v1', memoria.NAMES_FRESH)
        if known:
            known['episodes'].update({'%s:%s' % (season, n): title for n, title in titles.items()})
            self.memory.dirty = True

    def _season_known(self, known):
        """False se la stagione o l'episodio richiesti sono piu' nuovi di quello che si ricorda."""
        if self.kind == 'movie' or self.season is None:
            return True
        data = (known.get('seasons') or {}).get(str(self.season))
        if not data or (data['count'] or 0) < (self.episode or 0):
            return False
        return self.episode is None or '%s:%s' % (self.season, self.episode) in (known.get('episodes') or {})

    def _restore(self, known):
        self.title = known['title'] or self.title
        self.year = known['year'] or self.year
        self.names = set(known['names'])
        self.other_titles = known['other_titles']
        self.animation = known['animation']
        self.poster = known.get('poster') or ''
        self.seasons = {int(k): {'names': set(v['names']), 'count': v['count']} for k, v in known['seasons'].items()}

    def _load_from_tmdb(self):
        kind = 'movie' if self.kind == 'movie' else 'tv'
        path = '%s/%s' % (kind, self.tmdb_id)
        extra = 'alternative_titles'
        season_key = 'season/%s' % self.season
        if kind == 'tv' and self.season is not None:
            extra += ',' + season_key         # titoli degli episodi nella stessa risposta
        it, en = tmdb_dati.together((path, {'language': 'it-IT', 'append_to_response': extra}),
                                    (path, {'language': 'en-US'}))
        self.details = it
        key = 'title' if kind == 'movie' else 'name'
        self.title = it.get(key) or self.title or en.get(key, '')
        date = it.get('release_date' if kind == 'movie' else 'first_air_date') or ''
        self.year = to_int(date[:4]) or self.year
        self.poster = tmdb_dati.image(it.get('poster_path'), 'w342')
        if it.get('genres'):
            self.animation = any(g.get('id') == 16 for g in it['genres'])
        for data in (it, en):
            for s in data.get('seasons') or []:
                n = to_int(s.get('season_number'))
                if n is None:
                    continue
                entry = self.seasons.setdefault(n, {'names': set(), 'count': s.get('episode_count') or 0})
                name = norm(s.get('name'))
                if name and not _GENERIC_SEASON.match(name) and not name.isdigit():
                    entry['names'].add(name)
                    for piece in name.split(' and '):   # "phantom blood and battle tendency"
                        if len(piece) > 4:
                            entry['names'].add(piece)
        season_names = set(n for s in self.seasons.values() for n in s['names'])
        alt = it.get('alternative_titles') or {}
        alt = alt.get('titles') or alt.get('results') or []
        candidates = [it.get(key), en.get(key), it.get('original_' + key)] + [a.get('title') for a in alt]
        for c in candidates:
            n = norm(c)
            # i titoli alternativi del tipo "Serie: Nome stagione" non sono il nome della serie
            if n and len(n) > 2 and n not in _STOP and not any(sn in n for sn in season_names):
                self.names.add(n)
        # romaji: titolo giapponese scritto in lettere latine, quello che usano molti siti di anime
        romaji = [a.get('title') for a in alt if a.get('iso_3166_1') == 'JP' and len(norm(a.get('title'))) > 4]
        seen = {norm(self.title)}
        for c in [en.get(key)] + romaji[:2]:
            if c and norm(c) not in seen:
                seen.add(norm(c))
                self.other_titles.append(c)
        episodes = {'%s:%s' % (self.season, e.get('episode_number')): e.get('name') or ''
                    for e in (it.get(season_key) or {}).get('episodes') or []}
        self.episode_title = episodes.get('%s:%s' % (self.season, self.episode), '')
        old = self.memory.get('nomi', 'v1', memoria.NAMES_FRESH) or {}
        episodes = dict(old.get('episodes') or {}, **episodes)      # le altre stagioni gia' lette
        if it.get(key):
            self.memory.put('nomi', 'v1', {
                'title': self.title, 'year': self.year, 'names': sorted(self.names),
                'other_titles': self.other_titles, 'animation': self.animation, 'poster': self.poster,
                'episodes': episodes,
                'seasons': {str(k): {'names': sorted(v['names']), 'count': v['count']}
                            for k, v in self.seasons.items()}})

    @property
    def query(self):
        return self.title.split(' - ')[0]

    def absolute_episode(self):
        """Numero assoluto dell'episodio (per i siti che non dividono le stagioni)."""
        before = sum(v['count'] for k, v in self.seasons.items() if k and 0 < k < (self.season or 1))
        return before + (self.episode or 0)

    # ------------------------------------------------------------ confronto titoli

    def match(self, it):
        """None se il risultato non e' questo titolo, altrimenti {'season', 'part', 'label'}."""
        if self.kind == 'movie' and it.contentType == 'tvshow':
            return None
        if self.kind == 'tv' and it.contentType == 'movie':
            return None
        raw = it.contentSerieName or it.contentTitle or it.fulltitle or clean_title(it)
        n = norm(raw)
        n = re.sub(r'\b(sub ita|subita|ita|eng|hd|fullhd|4k)\b', ' ', n)
        n = re.sub(r'\b(19|20)\d\d\b\s*$', ' ', n)
        n = ' '.join(n.split())
        rest = None
        for name in sorted(self.names, key=len, reverse=True):
            if n == name:
                rest = ''
                break
            if n.startswith(name + ' '):
                rest = n[len(name) + 1:]
                break
        if rest is None:
            return None
        if self.kind == 'movie':
            year = to_int(it.infoLabels.get('year'))
            if rest or (year and self.year and abs(year - self.year) > 1):
                return None
            return {'season': None, 'part': None, 'label': raw}
        if _EXTRA.search(rest):
            return None
        season, part = None, None
        best = ''
        for num, data in self.seasons.items():
            for sn in data['names']:
                if len(sn) > len(best) and (' %s ' % sn) in (' %s ' % rest):
                    season, best = num, sn
        rest2 = (' %s ' % rest).replace(' %s ' % best, ' ', 1).strip() if best else rest
        m = (re.search(r'\b(?:parte|part|cour)\s*(\d+)\b', rest2)
             or re.search(r'\b(\d+)(?:st|nd|rd|th)\b(?:\s+\d+(?:st|nd|rd|th))*\s*(?:stage|cour|part)\b', rest2))
        if m:                                   # "Parte 2", "2nd Stage", "2nd 3rd Stage"
            part = int(m.group(1))
            rest2 = rest2.replace(m.group(0), ' ').strip()
        if season is None and rest2:
            m = (re.search(r'\b(?:stagione|season|serie)\s*(\d+)\b', rest2)
                 or re.search(r'\b(\d+)(?:st|nd|rd|th) season\b', rest2)
                 or re.match(r'^(\d{1,2})$', rest2))
            if m:
                season = int(m.group(1))
            elif any(v['names'] for v in self.seasons.values()):
                return None        # parla di un'altra cosa (spin-off, film...)
        year = to_int(it.infoLabels.get('year'))
        if season is None and not rest2 and year and self.year and abs(year - self.year) > 1:
            return None        # stesso nome, altra serie (es. remake o live action)
        if season is not None and part is None and best:
            m = re.match(r'^(\d{1,2})$', rest2)   # "Stardust Crusaders 2"
            if m:
                part = int(m.group(1))
        return {'season': season, 'part': part, 'label': raw}


# ---------------------------------------------------------------- ricerca

class Source(object):
    """Una fonte pronta: sito + elemento S4Me da riprodurre (o da cui scegliere)."""

    def __init__(self, channel, item, lang='', detail='', needs_choice=False):
        self.channel, self.item, self.lang, self.detail = channel, item, lang, detail
        self.needs_choice = needs_choice      # l'episodio va scelto a mano


class _Once(object):
    """Esegue una funzione una volta sola per chiave; chi arriva dopo aspetta lo stesso risultato."""

    def __init__(self):
        self._lock = threading.Lock()
        self._results = {}

    def __call__(self, key, function, *args):
        with self._lock:
            future = self._results.get(key)
            mine = future is None
            if mine:
                future = self._results[key] = futures.Future()
        if mine:
            try:
                future.set_result(function(*args))
            except Exception as e:
                with self._lock:              # un errore non si ricorda: si puo' riprovare
                    self._results.pop(key, None)
                future.set_exception(e)
        return future.result()


class Sites(object):
    """I siti abilitati e i loro risultati per un titolo.

    Resta valido per tutti gli episodi della stessa serie: la ricerca su un sito e l'elenco
    degli episodi di una stagione si fanno una volta sola.
    """

    def __init__(self, target):
        self.target = target
        self.channels = []                    # [(id, nome)]
        self.cancel = threading.Event()
        self._once = _Once()
        self._next_page = None
        self._anime = set()

    def prepare(self):
        """Elenco dei siti su cui cercare (torrent esclusi, anime solo per l'animazione)."""
        return self._once('channels', self._prepare)

    def _prepare(self):
        from platformcode import config
        veloce.install()
        self._next_page = norm(config.get_localized_string(30992))
        result = []
        for ch, title, categories in self._enabled():
            if 'torrent' in categories:
                continue
            anime_only = 'anime' in categories and not set(categories) & {'movie', 'tvshow'}
            if anime_only and self.target.kind == 'tv' and self.target.animation is False:
                log('%s skipped: not an animation' % ch)
                continue
            result.append((ch, title, 'anime' in categories))
        self.channels = [(ch, title) for ch, title, _ in result]
        self._anime = set(ch for ch, _, anime in result if anime)
        return self.channels

    def _enabled(self):
        """[(id, nome, categorie)] dei siti attivi nella ricerca di Stream4Me.

        Stream4Me li ricava leggendo i file di tutti i suoi canali (mezzo secondo su una TV):
        l'elenco si conserva finche' non cambiano la sua versione o le impostazioni dei canali.
        """
        from platformcode import config
        folder = os.path.join(config.get_data_path(), 'settings_channels')
        try:
            stamp = sorted((f.name, int(f.stat().st_mtime)) for f in os.scandir(folder))
        except OSError:
            stamp = []
        stamp = hashlib.md5(repr((config.get_addon_version(), stamp)).encode('utf-8')).hexdigest()
        path = data_file('siti-%s.json' % self.mode)
        cached = read_json(path) or {}
        if cached.get('stamp') == stamp:
            return cached['sites']
        from specials import search as s4search
        from core.item import Item
        channels, titles = s4search.get_channels(Item(channel='search', mode=self.mode, contentType=self.mode))
        sites = []
        for ch, title in zip(channels, titles):
            # dal file del canale: get_channels trasforma 'anime' in 'tvshow' nella sua copia
            info = read_json(os.path.join(config.get_runtime_path(), 'channels', ch + '.json')) or {}
            sites.append([ch, title, info.get('categories') or []])
        write_json(path, {'stamp': stamp, 'sites': sites})
        return sites

    @property
    def mode(self):
        return 'movie' if self.target.kind == 'movie' else 'tvshow'

    def is_anime(self, ch):
        return ch in self._anime

    def groups(self, ch, season):
        return candidate_groups(self.matches(ch), season, self.is_anime(ch))

    def module(self, ch):
        module = __import__('channels.%s' % ch, fromlist=['channels.%s' % ch])
        veloce.prepare_channel(module)
        return module

    # -- risultati della ricerca

    def matches(self, ch):
        """[(elemento, {'season', 'part', 'label'})] del sito che sono davvero questo titolo."""
        return self._once(('matches', ch), self._matches, ch)

    def forget(self, ch):
        """Il risultato ricordato non vale piu': la prossima volta si cerca di nuovo sul sito."""
        self.target.memory.drop('siti', ch)
        with self._once._lock:
            for key in [k for k in self._once._results if k[1:2] == (ch,)]:
                self._once._results.pop(key)

    def from_memory(self, ch):
        return self.target.memory.get('siti', ch, memoria.SITES_FRESH) is not None

    def _matches(self, ch):
        from core.item import Item
        module = self.module(ch)
        host = getattr(module, 'host', '') or ''
        known = self.target.memory.get('siti', ch, memoria.SITES_FRESH)
        if known and known['host'] == host:
            log('%s: %d match from memory' % (ch, len(known['shows'])))
            return [(Item().fromurl(url), m) for url, m in known['shows']]
        started = time.time()
        actions = [a for a in getattr(module, 'mainlist')(Item(channel=ch, global_search=True))
                   if a.action == 'search' and (a.contentType in (self.mode, 'undefined'))]
        target = self.target
        first, later = [target.query], list(target.other_titles)
        if ch in self._anime and later:       # gli anime sui siti hanno spesso il titolo inglese
            first.append(later.pop(0))
        elif later:
            later = later[:1]                 # altrove il romaji non serve
        matched, seen, total = [], set(), 0
        for queries in (first, later):
            if matched or not queries or self.cancel.is_set():
                break
            jobs = [(a, q) for q in queries for a in actions]
            with futures.ThreadPoolExecutor(max_workers=4) as pool:
                answers = list(pool.map(lambda job: self._ask(ch, module, *job), jobs))
            for r in (r for answer in answers for r in answer):
                if not r.action or self._is_next_page(r):
                    continue
                if r.channel in ('', 'search'):
                    r.channel = ch
                total += 1
                key = (r.url, r.action, item_language(r))
                m = None if key in seen else target.match(r)
                if m:
                    seen.add(key)
                    matched.append((r, m))
        log('%s: %d results, %d match (%.1fs)' % (ch, total, len(matched), time.time() - started))
        if matched and not self.cancel.is_set():
            target.memory.put('siti', ch, {'host': host, 'shows': [[r.tourl(), m] for r, m in matched]})
        return matched

    def _ask(self, ch, module, action, text):
        from core.item import Item
        if self.cancel.is_set():
            return []
        try:
            return module.search(Item().fromurl(action.tourl()), text) or []
        except Exception as e:
            log('%s search error: %s' % (ch, e))
            return []

    def _is_next_page(self, it):
        t = norm(it.title)
        return (bool(self._next_page) and self._next_page in t) or t in ('next page', 'pagina successiva', 'successivo')

    # -- episodi

    def episodes(self, ch, show, season):
        """Episodi di un risultato (solo la stagione richiesta, se il sito le divide)."""
        return self._once(('episodes', ch, show.url, show.action, item_language(show), season),
                          list_episodes, self.module(ch), show, season)

    def preload(self, season):
        """Prepara i siti per una stagione prima che si scelga l'episodio (scheda della serie)."""
        def one(ch):
            try:
                for _lang, group, _ in self.groups(ch, season):
                    for r, _m in group:
                        if self.cancel.is_set():
                            return
                        self.episodes(ch, r, season)
            except Exception:
                log_error('%s preload failed' % ch)

        channels = [ch for ch, _ in self.prepare()]
        if channels:
            with futures.ThreadPoolExecutor(max_workers=len(channels)) as pool:
                list(pool.map(one, channels))


def candidate_groups(matched, season, anime=False):
    """[(lingua, [(elemento, m)], stagione riconosciuta)]: i risultati che possono avere l'episodio."""
    exact = [(r, m) for r, m in matched if m['season'] == season]
    plain = [(r, m) for r, m in matched if m['season'] is None]
    groups = {}
    for r, m in (exact or plain):
        groups.setdefault(item_language(r), []).append((r, m))
    if '' in groups and LANG_SUB not in groups and (anime or LANG_ITA in groups):
        groups[LANG_SUB] = groups.pop('')      # anime: senza etichetta = sottotitolato
    for group in groups.values():
        group.sort(key=lambda rm: rm[1]['part'] or 1)
    return [(lang, group, bool(exact)) for lang, group in groups.items()]


class Search(object):
    """Ricerca di un film o di un episodio su tutti i siti abilitati.

    whole_title=True (aggiunta alla libreria): per le serie si ferma alla serie, senza
    cercare l'episodio; per i film tiene solo i risultati che sono gia' il film.
    sites: un oggetto Sites gia' preparato per la stessa serie.
    prepare: funzione da chiamare prima di cercare (carica Stream4Me e i dati del titolo
    mentre la finestra e' gia' aperta).
    """

    def __init__(self, target, on_source, workers=8, whole_title=False, sites=None, prepare=None):
        self.target = target
        self.whole_title = whole_title
        self.on_source = on_source
        self.prepare = prepare
        self.cancel = threading.Event()
        self.sites = sites
        if sites is None:
            self.sites = Sites(target)
            self.sites.cancel = self.cancel
        # con una fonte gia' pronta dalla memoria i siti si cercano solo se serve (resume):
        # su una TV lenta la ricerca rallenterebbe l'avvio del video
        self.lazy = False
        self.resume = threading.Event()
        self.channels = []
        self.done_channels = 0
        self.found = 0
        self.ready = False                    # titolo letto: si sa cosa si cerca
        self.finished = False
        self.workers = workers
        self._seen = set()
        self._missing = {}                    # sito -> [(lingua, (elemento, m))] senza l'episodio
        self._lock = threading.Lock()
        self._thread = None

    # -- avvio

    def start(self):
        self._thread = threading.Thread(target=self._run, name='s4me-bridge-search')
        self._thread.start()

    def wait(self, timeout):
        """Aspetta che i siti ancora in corso rispondano (dopo cancel non ne partono altri)."""
        if self._thread:
            self._thread.join(timeout)
        return self.finished

    def _run(self):
        started = time.time()
        try:
            if self.prepare:
                self.prepare()
            self.ready = True
            if self.cancel.is_set():
                return
            if not self.whole_title and self._from_memory() and self.lazy:
                while not self.resume.wait(0.2):
                    if self.cancel.is_set():
                        return
            channels = [ch for ch, _ in self.sites.prepare()]
            self.channels = self.sites.channels
            log('searching "%s" %s on %d sites: %s' % (
                self.target.query, self.target.other_titles, len(channels), channels))
            if not channels:
                return
            with futures.ThreadPoolExecutor(max_workers=self.workers) as pool:
                jobs = [pool.submit(self._search_channel, ch) for ch in channels]
                for job in futures.as_completed(jobs):
                    with self._lock:
                        self.done_channels += 1
                    try:
                        job.result()
                    except Exception:
                        log_error('search failed')
        except Exception:
            log_error('search failed')
        finally:
            self.finished = True
            self.target.memory.save()
            log('search done in %.1fs, %d sources' % (time.time() - started, self.found))

    def _episode_key(self, ch, lang, episode=None):
        return '%s:%s|%s|%s' % (self.target.season, episode or self.target.episode, ch, lang)

    def _from_memory(self):
        """L'episodio gia' trovato quando si e' aperto il precedente, sulla stessa fonte."""
        choice = self.target.memory.choice
        if self.target.kind != 'tv' or not choice:
            return False
        known = self.target.memory.get('episodi', self._episode_key(choice[0], choice[1]), memoria.EPISODES_FRESH)
        if known:
            from core.item import Item
            log('episode from memory: %s %s' % (choice[0], choice[1]))
            self._emit(Source(choice[0], Item().fromurl(known['item']), choice[1], known['label']))
        return bool(known)

    # -- un sito

    def _search_channel(self, ch):
        if self.cancel.is_set():
            return
        remembered = self.sites.from_memory(ch)
        matched = self.sites.matches(ch)
        if self.target.kind == 'movie':
            for r, m in matched:
                needs = r.action not in ('findvideos', 'play')
                if not (needs and self.whole_title):
                    self._emit(Source(ch, r, item_language(r), quality_tags(r), needs_choice=needs))
        elif self.whole_title:
            for r, m in matched:               # ogni stagione o parte del sito e' una voce
                self._emit(Source(ch, r, item_language(r), m['label']))
        elif matched:
            complete = self._resolve_series(ch, matched)
            if not complete and remembered and not self.cancel.is_set():
                # quello che si ricordava non basta piu' (stagione nuova, pagina spostata): si cerca di nuovo
                log('%s: memory out of date, searching again' % ch)
                self.sites.forget(ch)
                self._resolve_series(ch, self.sites.matches(ch), last_try=True)
            elif not complete:
                self._emit_choices(ch)

    # -- serie: trova l'episodio sul sito

    def _resolve_series(self, ch, matched, last_try=False):
        """Consegna l'episodio in ogni lingua. False se in qualche lingua non si trova."""
        missing = self._missing[ch] = []
        for lang, group, season_matched in candidate_groups(matched, self.target.season, self.sites.is_anime(ch)):
            if self.cancel.is_set():
                return True
            try:
                found = self._find_episode(ch, group, season_matched)
            except Exception:
                log_error('%s episode lookup failed' % ch)
                found = None
            if not found:
                missing.append((lang, group[0]))
                continue
            ep, show_label, following = found
            variant = self.short_label(show_label)

            def label(n):                       # "Ep. 1 di Steel Ball Run 2nd - 3rd Stage"
                return 'Ep. %s%s' % (n, ' di ' + variant if variant else '')

            memory = self.target.memory
            for step, it in enumerate([ep] + following):
                memory.put('episodi', self._episode_key(ch, lang, self.target.episode + step),
                           {'item': it.tourl(), 'label': label(ep_number(it) or self.target.episode + step)})
            self._emit(Source(ch, ep, lang, label(ep_number(ep) or self.target.episode)))
        if last_try:
            self._emit_choices(ch)
        return not missing

    def _emit_choices(self, ch):
        for lang, (r, m) in self._missing.get(ch) or []:
            self._emit(Source(ch, r, lang, '%s · scegli l\'episodio' % m['label'], needs_choice=True))

    def short_label(self, raw):
        """Solo la parte che distingue la variante: "JoJo: Stone Ocean Parte 2 (ITA)" -> "Stone Ocean Parte 2"."""
        text = re.sub(r'\s*[\(\[]\s*(sub[\s\-]*)?ita\s*[\)\]]', '', raw or '', flags=re.I).strip()
        for sep in (':', ' - ', ' – '):
            if sep in text:
                head, tail = text.split(sep, 1)
                if norm(head) in self.target.names:
                    return tail.strip()
        return '' if norm(text) in self.target.names else text

    def _find_episode(self, ch, group, season_matched):
        """(episodio, nome del risultato, [episodi successivi dello stesso elenco]), o None."""
        S, E = self.target.season, self.target.episode
        offset = 0
        reliable = True
        for idx, (r, m) in enumerate(group):
            eps = self.sites.episodes(ch, r, S)
            log('  %s "%s": %d episodes, seasons=%s, first=%s' % (
                r.channel, m['label'], len(eps),
                sorted(set(to_int(e.infoLabels.get('season')) for e in eps) - {None}),
                [(clean_title(e), ep_number(e)) for e in eps[:3]]))
            if not eps:
                reliable = False
                continue
            seasons = set(to_int(e.infoLabels.get('season')) for e in eps) - {None, 0}
            if S in seasons:                    # il sito conosce le stagioni: S/E esatti
                found = pick(E, [e for e in eps if to_int(e.infoLabels.get('season')) == S])
                if found:
                    return found[0], m['label'], found[1:]
                continue
            if len(seasons) > 1:                # stagioni diverse da quella cercata
                continue
            numbers = [ep_number(e) for e in eps if ep_number(e)]
            if not season_matched:
                wanted = E if S in (1, None) else self.target.absolute_episode()
            elif idx == 0 and (m['part'] or 1) == 1:
                wanted = E                      # prima (o unica) parte
            elif numbers and min(numbers) > 1:
                wanted = E                      # numerazione che prosegue tra le parti
            elif reliable and idx == (m['part'] or 1) - 1:
                wanted = E - offset             # parte successiva numerata da 1
            else:
                wanted = None                   # manca una parte precedente: non si puo' contare
            found = pick(wanted, eps)
            if found:
                return found[0], m['label'], found[1:]
            if not numbers:
                reliable = False
            offset += max(numbers + [len(eps)])
        return None

    # -- consegna

    def _emit(self, source):
        key = (source.channel, source.item.url, source.item.action, source.lang)
        with self._lock:
            if key in self._seen or self.cancel.is_set():
                return
            self._seen.add(key)
            self.found += 1
        log('source: %s %s %s (%s)' % (source.channel, source.lang, source.detail, source.item.action))
        self.on_source(source)


def quality_tags(it):
    """Etichette di qualita' del titolo ("[HD]", "[4K]"...), senza lingua e nome del sito."""
    tags = re.findall(r'\[(?!/?(?:B|I|COLOR))([^\]]+)\]', it.title or '')
    skip = {'ita', 'sub-ita', 'sub ita', (it.channel or '').lower()}
    return ' '.join(t for t in tags if t.strip().lower() not in skip)


def pick(wanted, eps, following=4):
    """L'episodio con quel numero e, dopo, quelli consecutivi dello stesso elenco."""
    result = []
    while wanted and len(result) <= following:
        hit = [e for e in eps if ep_number(e) == wanted + len(result)]
        if not hit:
            break
        result.append(hit[0])
    return result


def playable(items):
    return [it for it in items if it.action in ('findvideos', 'play')]


def list_episodes(module, show, season=None, max_pages=8):
    """Episodi di una serie su un sito, entrando nella cartella della stagione se serve."""
    with veloce.one_season(season):
        return _list_episodes(module, show, season, max_pages)


def _list_episodes(module, show, season, max_pages):
    show = show.clone()                       # alcuni canali scrivono sull'elemento ricevuto
    items = getattr(module, show.action)(show) or []
    eps = playable(items)
    if not eps:
        folders = [it for it in items if it.action and it.action not in ('findvideos', 'play')]
        pick = [f for f in folders if to_int(f.infoLabels.get('season')) == season]
        if not pick and len(folders) == 1:
            pick = folders
        if pick:
            items = getattr(module, pick[0].action)(pick[0]) or []
            eps = playable(items)
    # pagine successive dell'elenco episodi
    pages = 0
    while pages < max_pages:
        nxt = [it for it in items if it.action and it.action not in ('findvideos', 'play')
               and re.search(r'(?i)successiv|next|>>|»', it.title or '')]
        if not nxt:
            break
        items = getattr(module, nxt[0].action)(nxt[0]) or []
        eps += playable(items)
        pages += 1
    return eps
