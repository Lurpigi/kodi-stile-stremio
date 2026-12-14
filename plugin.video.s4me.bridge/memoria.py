# -*- coding: utf-8 -*-
"""Quello che il ponte ricorda di ogni titolo, per non rifare ogni volta le stesse ricerche.

Un file per titolo in addon_data/plugin.video.s4me.bridge/memoria/ (tv-<id>.json, movie-<id>.json):
  nomi    titoli e stagioni letti da TMDB (fonti.Target);
  siti    per ogni sito, i risultati della ricerca che sono davvero questo titolo;
  episodi gli episodi gia' trovati e i successivi dello stesso elenco, pronti da aprire;
  scelta  [sito, lingua, server] dell'ultima fonte usata: il prossimo episodio parte da li';
  ultimo  [stagione, episodio] aperto per ultimo.
"""
import os
import threading
import time

import comune

NAMES_FRESH = 3 * 24 * 3600      # nomi e stagioni da TMDB
SITES_FRESH = 14 * 24 * 3600     # risultati della ricerca sui siti
EPISODES_FRESH = 14 * 24 * 3600  # episodi gia' trovati
MAX_EPISODES = 24
MAX_FILES = 300
FOLDER = 'memoria'


class Memory(object):
    def __init__(self, kind, tmdb_id):
        self.path = comune.data_file(FOLDER, '%s-%s.json' % (kind, ''.join(c for c in str(tmdb_id) if c.isalnum())))
        self.data = comune.read_json(self.path, {})
        if not isinstance(self.data, dict):
            self.data = {}
        self.lock = threading.RLock()
        self.dirty = False

    # -- valori con scadenza

    def get(self, section, key, max_age):
        with self.lock:
            entry = (self.data.get(section) or {}).get(key)
        if entry and 0 <= time.time() - entry.get('t', 0) < max_age:
            return entry.get('v')
        return None

    def put(self, section, key, value):
        with self.lock:
            self.data.setdefault(section, {})[key] = {'t': int(time.time()), 'v': value}
            self.dirty = True

    def drop(self, section, key):
        with self.lock:
            if (self.data.get(section) or {}).pop(key, None) is not None:
                self.dirty = True

    # -- scelta e ultimo episodio

    @property
    def choice(self):
        value = self.data.get('scelta')
        return value if isinstance(value, list) and len(value) == 3 else None

    @property
    def last(self):
        value = self.data.get('ultimo')
        return value if isinstance(value, list) and len(value) == 2 else None

    def remember(self, choice=None, last=None):
        with self.lock:
            if choice:
                self.data['scelta'] = list(choice)
            if last:
                self.data['ultimo'] = list(last)
            self.dirty = True

    # -- file

    def save(self):
        with self.lock:
            if not self.dirty:
                return
            episodes = self.data.get('episodi') or {}
            if len(episodes) > MAX_EPISODES:         # restano i piu' recenti
                keep = sorted(episodes, key=lambda k: episodes[k].get('t', 0), reverse=True)[:MAX_EPISODES]
                self.data['episodi'] = {k: episodes[k] for k in keep}
            try:
                comune.write_json(self.path, self.data)
                self.dirty = False
            except OSError as e:
                comune.log('memory not saved: %s' % e)


def clean():
    """Tiene i MAX_FILES titoli piu' recenti (chiamata dal servizio, una volta per avvio)."""
    folder = comune.data_file(FOLDER)
    try:
        files = [os.path.join(folder, n) for n in os.listdir(folder)]
        files.sort(key=os.path.getmtime, reverse=True)
        for path in files[MAX_FILES:]:
            os.remove(path)
    except OSError:
        pass
