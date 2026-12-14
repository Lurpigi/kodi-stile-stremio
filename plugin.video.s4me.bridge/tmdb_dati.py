# -*- coding: utf-8 -*-
"""Richieste dirette a TMDB, senza caricare Stream4Me ne' TMDb Helper.

La chiave e' quella di Stream4Me, letta dal suo file core/tmdb.py: cosi' il ponte non ne
contiene una sua. Un titolo si legge con una o due richieste in tutto.
"""
import json
import os
import re
import threading
import time
from urllib.parse import urlencode
from urllib.request import Request, urlopen

import comune

IMAGES = 'https://image.tmdb.org/t/p/'
_key = {}


def image(path, size):
    return IMAGES + size + path if path else ''


def api():
    """(indirizzo, chiave) come li usa Stream4Me."""
    if not _key:
        import xbmcaddon
        import xbmcvfs
        path = xbmcvfs.translatePath(xbmcaddon.Addon(comune.S4ME_ID).getAddonInfo('path'))
        with open(os.path.join(path, 'core', 'tmdb.py'), encoding='utf-8') as f:
            text = f.read()
        host = re.search(r'''^host\s*=\s*['"]([^'"]+)''', text, re.M)
        key = re.search(r'''^api\s*=\s*['"]([^'"]+)''', text, re.M)
        if not key:
            raise ValueError('chiave TMDB non trovata in Stream4Me')
        _key['host'] = host.group(1) if host else 'https://api.themoviedb.org/3'
        _key['key'] = key.group(1)
    return _key['host'], _key['key']


def get(path, **params):
    """Risposta di TMDB, {} se il titolo non esiste. Riprova una volta se la rete cade."""
    host, key = api()
    params['api_key'] = key
    url = '%s/%s?%s' % (host, path, urlencode(params))
    for attempt in (1, 2):
        try:
            with urlopen(Request(url, headers={'Accept': 'application/json'}), timeout=8) as answer:
                return json.loads(answer.read().decode('utf-8'))
        except Exception as e:
            if getattr(e, 'code', None) == 404:
                return {}
            if attempt == 2:
                raise
            time.sleep(0.3)


def together(*calls):
    """Esegue piu' richieste nello stesso momento; un errore vale {}."""
    results = [{}] * len(calls)

    def run(n, path, params):
        try:
            results[n] = get(path, **params) or {}
        except Exception as e:
            comune.log('tmdb %s failed: %s' % (path, e))

    threads = [threading.Thread(target=run, args=(n, path, params)) for n, (path, params) in enumerate(calls)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    return results
