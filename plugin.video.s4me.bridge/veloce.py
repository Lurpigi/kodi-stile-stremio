# -*- coding: utf-8 -*-
"""Scorciatoie per i moduli di Stream4Me, valide solo dentro il processo del ponte.

I file di Stream4Me non cambiano: si sostituiscono alcune funzioni gia' caricate in memoria.
  - durante la ricerca nessun sito chiede a TMDB i dati di ogni risultato (no_tmdb_lookups);
  - le pagine di StreamingCommunity e AnimeUnity sono un unico testo JSON da 400 KB pieno di
    &quot;: la conversione di Stream4Me chiama una funzione Python per ognuna (~2 s per pagina
    su una TV), qui si sostituiscono in blocco;
  - StreamingCommunity scarica tutte le stagioni di una serie, una dopo l'altra: se serve una
    sola stagione si scarica solo quella (one_season).
Se una versione futura di Stream4Me non ha piu' queste funzioni, si usa il suo modo normale.
"""
import html
import json
import re
import threading

import comune

_season = threading.local()
_installed = set()
# gli unici codici che i siti usano in quantita'; '&amp;' resta alla funzione originale
_COMMON = (('&quot;', '"'), ('&#039;', "'"), ('&#39;', "'"), ('&lt;', '<'), ('&gt;', '>'))


def _fast_unescape(original):
    def unescape(text, *args, **kwargs):
        if isinstance(text, str) and len(text) > 2000:
            for code, char in _COMMON:
                text = text.replace(code, char)
            if '&' not in text:
                return text
        return original(text, *args, **kwargs)
    return unescape


def install():
    """Conversione veloce delle pagine (una volta sola per processo)."""
    if 'unescape' in _installed:
        return
    _installed.add('unescape')
    from core import scrapertools
    html.unescape = _fast_unescape(html.unescape)
    if hasattr(scrapertools, 'decodeHtmlentities'):
        scrapertools.decodeHtmlentities = _fast_unescape(scrapertools.decodeHtmlentities)


def no_tmdb_lookups():
    """Spegne le richieste a TMDB per ogni elemento delle liste. Ritorna la funzione che le riaccende.

    L'impostazione 'tmdb_active' di Stream4Me non basta: alcuni canali (AnimeUnity) le
    chiedono comunque, con forced=True. E scriverla varrebbe anche per le liste aperte nel
    frattempo: qui il cambio vale solo per questo processo.
    """
    from core import tmdb
    names = ('set_infoLabels', 'set_infoLabels_itemlist', 'set_infoLabels_item')
    originals = {name: getattr(tmdb, name) for name in names if hasattr(tmdb, name)}

    def nothing(source=None, *args, **kwargs):
        return [0] * len(source) if isinstance(source, list) else 0

    for name in originals:
        setattr(tmdb, name, nothing)

    def restore():
        for name, function in originals.items():
            setattr(tmdb, name, function)

    return restore


def prepare_channel(module):
    """Scorciatoie di un canale appena importato."""
    name = getattr(module, '__name__', '')
    if name.endswith('streamingcommunity') and name not in _installed and hasattr(module, 'get_data'):
        _installed.add(name)
        module.get_data = _season_only(_read_page(module.get_data))


class one_season(object):
    """with one_season(3): le funzioni dei canali vedono solo la stagione 3."""

    def __init__(self, season):
        self.season = season

    def __enter__(self):
        _season.number, _season.pages = self.season, {}

    def __exit__(self, *_):
        _season.number, _season.pages = None, {}


def _read_page(original):
    """La pagina senza le pulizie che Stream4Me fa su tutto il testo prima di cercarci i dati."""
    def get_data(url):
        from core import httptools
        text = httptools.downloadpage(url, ignore_response_code=True).data or ''
        found = re.search(r'data-page="([^"]+)', text)
        if not found:
            return original(url)
        return json.loads(html.unescape(found.group(1)))
    return get_data


def _season_only(original):
    def get_data(url):
        number = getattr(_season, 'number', None)
        if number is None or not re.search(r'/titles/[^/]+(/season-\d+)?$', url):
            return original(url)
        pages = _season.pages
        if url in pages:
            return pages[url]
        if '/season-' in url:
            return original(url)
        # la pagina della stagione contiene anche l'elenco delle stagioni: ne basta una
        wanted = '%s/season-%s' % (url, number)
        page = original(wanted)
        try:
            title = page['props']['title']
            mine = [s for s in title['seasons'] if str(s['number']) == str(number)]
            loaded = page['props']['loadedSeason']
            if not mine or str(loaded['number']) != str(number):
                title['seasons'] = []           # il sito non ha questa stagione
                return page
            title['seasons'] = mine
            pages[wanted] = page
            return page
        except (KeyError, TypeError) as e:
            comune.log('one season shortcut not usable: %s' % e)
            _season.number = None
            return original(url)
    return get_data


class pages_once(object):
    """with pages_once(): la stessa pagina non si scarica due volte (lo fanno alcuni server)."""

    def __enter__(self):
        from core import httptools
        self.original = original = httptools.downloadpage
        pages = {}

        def downloadpage(url, **options):
            if set(options) - {'ignore_response_code'}:
                return original(url, **options)
            if url not in pages:
                pages[url] = original(url, **options)
            return pages[url]

        httptools.downloadpage = downloadpage

    def __exit__(self, *_):
        from core import httptools
        httptools.downloadpage = self.original
