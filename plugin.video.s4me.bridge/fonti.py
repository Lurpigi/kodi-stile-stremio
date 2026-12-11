# -*- coding: utf-8 -*-
"""Ricerca delle fonti su tutti i siti di Stream4Me, in parallelo e progressiva.

Rispetto alla ricerca globale di S4Me (specials/search.channel_search):
- non chiede a TMDB i dati di ogni singolo risultato (centinaia di richieste);
  i risultati si riconoscono confrontando i titoli con quelli noti a TMDB
  (italiano, originale, titoli alternativi e nomi delle stagioni), letti una
  volta sola all'inizio;
- ogni fonte trovata viene consegnata subito (callback), senza aspettare i siti lenti;
- per le serie risolve gia' l'episodio richiesto, anche quando un sito anime divide
  una stagione TMDB in piu' "serie" (es. "Stone Ocean Parte 2").
"""
import re
import threading
import time
import unicodedata
from concurrent import futures

LANG_ITA, LANG_SUB = 'ITA', 'Sub-ITA'
_GENERIC_SEASON = re.compile(r'^(stagione|season|serie|series|speciali|specials?|parte|part|episodi|episodes)\b')
_STOP = {'and', 'the', 'il', 'la', 'le', 'lo', 'gli', 'una', 'uno', 'serie', 'film', 'anime'}
_EXTRA = re.compile(r'\b(ova|oav|movie|film|special|speciale|recap|live action|spin off)\b')


def log(msg):
    import xbmc
    xbmc.log('[s4me.bridge] %s' % msg, xbmc.LOGINFO)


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
        self.seasons = {}                     # numero -> {'names': set, 'count': int}
        self.episode_title = ''

    def load(self):
        from core import tmdb
        kind = 'movie' if self.kind == 'movie' else 'tv'
        base = '%s/%s/%s?api_key=%s' % (tmdb.host, kind, self.tmdb_id, tmdb.api)
        it = tmdb.Tmdb.get_json(base + '&language=it-IT&append_to_response=alternative_titles') or {}
        en = tmdb.Tmdb.get_json(base + '&language=en-US') or {}
        key = 'title' if kind == 'movie' else 'name'
        self.title = it.get(key) or self.title or en.get(key, '')
        date = it.get('release_date' if kind == 'movie' else 'first_air_date') or ''
        self.year = to_int(date[:4]) or self.year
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
        candidates = [it.get(key), en.get(key), it.get('original_' + key)]
        candidates += [a.get('title') for a in (alt.get('titles') or alt.get('results') or [])]
        for c in candidates:
            n = norm(c)
            # i titoli alternativi del tipo "Serie: Nome stagione" non sono il nome della serie
            if n and len(n) > 2 and n not in _STOP and not any(sn in n for sn in season_names):
                self.names.add(n)
        if self.kind == 'tv' and self.season is not None and self.episode is not None:
            ep = tmdb.Tmdb.get_json('%s/tv/%s/season/%s/episode/%s?api_key=%s&language=it-IT' % (
                tmdb.host, self.tmdb_id, self.season, self.episode, tmdb.api)) or {}
            self.episode_title = ep.get('name') or ''
        log('target %s %s "%s" (%s) names=%s seasons=%s' % (
            self.kind, self.tmdb_id, self.title, self.year, sorted(self.names),
            {k: sorted(v['names']) for k, v in self.seasons.items()}))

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


class Search(object):
    """Ricerca su tutti i siti abilitati.

    whole_title=True (aggiunta alla libreria): per le serie si fermano alla serie, senza
    cercare l'episodio; per i film tiene solo i risultati che sono gia' il film.
    """

    def __init__(self, target, on_source, workers=8, whole_title=False):
        self.target = target
        self.whole_title = whole_title
        self.on_source = on_source
        self.cancel = threading.Event()
        self.channels = []
        self.done_channels = 0
        self.found = 0
        self.finished = False
        self.workers = workers
        self._seen = set()
        self._lock = threading.Lock()
        self._next_page = None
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
        from platformcode import config
        from specials import search as s4search
        from core.item import Item
        started = time.time()
        mode = 'movie' if self.target.kind == 'movie' else 'tvshow'
        item = Item(channel='search', action='channel_search', mode=mode, contentType=mode,
                    text=self.target.query, title=self.target.query)
        try:
            self._next_page = norm(config.get_localized_string(30992))
            channels, titles = s4search.get_channels(item)
            pairs = [(c, t) for c, t in zip(channels, titles) if not is_torrent(c)]   # niente torrent
            channels = [c for c, _ in pairs]
            self.channels = pairs
            log('searching "%s" on %d sites: %s' % (item.text, len(channels), channels))
            with futures.ThreadPoolExecutor(max_workers=self.workers) as pool:
                jobs = [pool.submit(self._search_channel, ch, item, mode) for ch in channels]
                for job in futures.as_completed(jobs):
                    with self._lock:
                        self.done_channels += 1
                    try:
                        job.result()
                    except Exception:
                        import traceback
                        log(traceback.format_exc())
        finally:
            self.finished = True
            log('search done in %.1fs, %d sources' % (time.time() - started, self.found))

    # -- un sito

    def _search_channel(self, ch, item, mode):
        from core.item import Item
        if self.cancel.is_set():
            return
        t0 = time.time()
        module = __import__('channels.%s' % ch, fromlist=['channels.%s' % ch])
        actions = [a for a in getattr(module, 'mainlist')(Item(channel=ch, global_search=True))
                   if a.action == 'search' and (a.contentType in (mode, 'undefined'))]
        results = []
        for action in actions:
            if self.cancel.is_set():
                return
            try:
                results.extend(module.search(action, item.text) or [])
            except Exception as e:
                log('%s search error: %s' % (ch, e))
        matched = []
        for r in results:
            if not r.action or self._is_next_page(r):
                continue
            if r.channel in ('', 'search'):
                r.channel = ch
            m = self.target.match(r)
            if m:
                matched.append((r, m))
        log('%s: %d results, %d match (%.1fs)' % (ch, len(results), len(matched), time.time() - t0))
        if not matched:
            return
        if self.target.kind == 'movie':
            for r, m in matched:
                needs = r.action not in ('findvideos', 'play')
                if not (needs and self.whole_title):
                    self._emit(Source(ch, r, item_language(r), quality_tags(r), needs_choice=needs))
        elif self.whole_title:
            for r, m in matched:               # ogni stagione o parte del sito e' una voce
                self._emit(Source(ch, r, item_language(r), m['label']))
        else:
            self._resolve_series(ch, module, matched)

    def _is_next_page(self, it):
        t = norm(it.title)
        return (bool(self._next_page) and self._next_page in t) or t in ('next page', 'pagina successiva', 'successivo')

    # -- serie: trova l'episodio sul sito

    def _resolve_series(self, ch, module, matched):
        S, E = self.target.season, self.target.episode
        exact = [(r, m) for r, m in matched if m['season'] == S]
        plain = [(r, m) for r, m in matched if m['season'] is None]
        groups = {}
        for r, m in (exact or plain):
            groups.setdefault(item_language(r), []).append((r, m))
        if '' in groups and LANG_ITA in groups and LANG_SUB not in groups:
            groups[LANG_SUB] = groups.pop('')      # anime: senza etichetta = sottotitolato
        for lang, group in groups.items():
            if self.cancel.is_set():
                return
            group.sort(key=lambda rm: rm[1]['part'] or 1)
            try:
                found = self._find_episode(module, group, bool(exact))
            except Exception:
                import traceback
                log('%s episode lookup failed:\n%s' % (ch, traceback.format_exc()))
                found = None
            if found:
                ep, show_label = found
                label = 'Ep. %s' % (ep_number(ep) or E)
                variant = self.short_label(show_label)
                if variant:                     # "Ep. 1 di Steel Ball Run 2nd - 3rd Stage"
                    label += ' di ' + variant
                self._emit(Source(ch, ep, lang, label))
            else:
                r, m = group[0]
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

    def _find_episode(self, module, group, season_matched):
        S, E = self.target.season, self.target.episode
        offset = 0
        reliable = True
        for idx, (r, m) in enumerate(group):
            eps = list_episodes(module, r, S)
            log('  %s "%s": %d episodes, seasons=%s, first=%s' % (
                r.channel, m['label'], len(eps),
                sorted(set(to_int(e.infoLabels.get('season')) for e in eps) - {None}),
                [(clean_title(e), ep_number(e)) for e in eps[:3]]))
            if not eps:
                reliable = False
                continue
            seasons = set(to_int(e.infoLabels.get('season')) for e in eps) - {None, 0}
            if S in seasons:                    # il sito conosce le stagioni: S/E esatti
                hit = [e for e in eps if to_int(e.infoLabels.get('season')) == S and ep_number(e) == E]
                if hit:
                    return hit[0], m['label']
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
            hit = [e for e in eps if wanted and ep_number(e) == wanted]
            if hit:
                return hit[0], m['label']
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


def is_torrent(channel):
    from core import channeltools
    try:
        return 'torrent' in (channeltools.get_channel_parameters(channel) or {}).get('categories', [])
    except Exception:
        return False


def playable(items):
    return [it for it in items if it.action in ('findvideos', 'play')]


def list_episodes(module, show, season=None, max_pages=8):
    """Episodi di una serie su un sito, entrando nella cartella della stagione se serve."""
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
