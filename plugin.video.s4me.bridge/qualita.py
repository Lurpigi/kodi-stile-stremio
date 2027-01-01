# -*- coding: utf-8 -*-
"""Qualita' del video: impostazione "quality" del ponte.

I siti danno il video in due modi:
- un flusso con piu' risoluzioni (StreamingCommunity, AnimeUnity, RaiPlay...), aperto da
  inputstream.adaptive. Di suo sceglie in base alla velocita' misurata, cambia durante il video
  e non supera la risoluzione dello schermo: qui gli si puo' imporre una risoluzione fissa;
- un indirizzo per ogni risoluzione (alcuni server): si sceglie quello piu' adatto.
Se il sito ha un file solo non c'e' niente da scegliere.
"""
import xbmcaddon
import xbmcgui

import comune

AUTO, ASK = 0, 1
# stesso ordine dei valori in resources/settings.xml
NAMES = ('Automatica', 'Chiedi ogni volta', 'Massima', '4K (2160p)', '2K (1440p)',
         'Full HD (1080p)', 'HD (720p)', 'Bassa (480p)')
# altezza massima e nome che usa inputstream.adaptive
LIMITS = {2: (100000, '4K'), 3: (2160, '4K'), 4: (1440, '1440p'), 5: (1080, '1080p'),
          6: (720, '720p'), 7: (480, '480p')}


def current():
    try:
        value = int(xbmcaddon.Addon(comune.BRIDGE_ID).getSetting('quality') or AUTO)
    except ValueError:
        return AUTO
    return value if 0 <= value < len(NAMES) else AUTO


def name():
    return NAMES[current()]


def choose():
    """Chiede la qualita' e la ricorda per tutti i video."""
    value = xbmcgui.Dialog().select('Qualità del video', list(NAMES), preselect=current())
    if value >= 0:
        xbmcaddon.Addon(comune.BRIDGE_ID).setSetting('quality', str(value))
        comune.log('quality: %s' % NAMES[value])


def apply(listitem):
    """Flusso con piu' risoluzioni: dice a inputstream.adaptive come scegliere."""
    value = current()
    if value == AUTO or listitem.getProperty('inputstream') != 'inputstream.adaptive':
        return
    prefix = 'inputstream.adaptive.'
    if value == ASK:
        listitem.setProperty(prefix + 'stream_selection_type', 'ask-quality')
        return
    height, label = LIMITS[value]
    listitem.setProperty(prefix + 'stream_selection_type', 'fixed-res')
    listitem.setProperty(prefix + 'chooser_resolution_max', label)
    if height <= 720:       # i video protetti in Full HD spesso non partono: li' resta il limite di Kodi
        listitem.setProperty(prefix + 'chooser_resolution_secure_max', label)


def pick(heights):
    """Posizione della risoluzione da usare tra piu' indirizzi (0 = sconosciuta); None: chiedere."""
    value = current()
    known = [h for h in heights if h]
    if value in (AUTO, ASK) or not known:
        return None
    limit = LIMITS[value][0]
    below = [h for h in known if h <= limit]
    return heights.index(max(below) if below else min(known))
