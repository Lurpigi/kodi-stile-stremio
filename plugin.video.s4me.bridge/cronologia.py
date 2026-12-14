# -*- coding: utf-8 -*-
"""I titoli aperti di recente (scheda di una serie, fonti di un film), mostrati in Cerca.

Un solo file, addon_data/plugin.video.s4me.bridge/cronologia.json, dal piu' recente. Si puo'
togliere un titolo, cancellare tutto (cerca.py) o smettere di ricordare (impostazione history).
"""
import comune

MAX = 60


def _file():
    return comune.data_file('cronologia.json')


def entries():
    data = comune.read_json(_file(), [])
    return [e for e in data if isinstance(e, dict) and e.get('tmdb')] if isinstance(data, list) else []


def _without(kind, tmdb):
    return [e for e in entries() if (e.get('type'), str(e['tmdb'])) != (kind, str(tmdb))]


def add(kind, tmdb, title, year=None, poster=''):
    """kind: 'movie' o 'tv'."""
    if not title or not comune.setting('history'):
        return
    entry = {'type': kind, 'tmdb': str(tmdb), 'title': title, 'year': str(year or ''), 'poster': poster}
    comune.write_json(_file(), [entry] + _without(kind, tmdb)[:MAX - 1])


def remove(kind, tmdb):
    comune.write_json(_file(), _without(kind, tmdb))


def clear():
    comune.write_json(_file(), [])
