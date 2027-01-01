# -*- coding: utf-8 -*-
"""Cose usate da piu' parti del ponte: log, avvisi, file di dati, moduli di Stream4Me."""
import json
import os
import sys
import threading
import time

import xbmc
import xbmcaddon
import xbmcgui
import xbmcvfs

S4ME_ID = 'plugin.video.s4me'
S4ME = 'plugin://%s/' % S4ME_ID
BRIDGE = 'plugin://plugin.video.s4me.bridge/'
TMDBH = 'plugin://plugin.video.themoviedb.helper/'
DATA = 'special://profile/addon_data/plugin.video.s4me.bridge/'
HEADING = 'Stream4Me'


def log(msg):
    xbmc.log('[s4me.bridge] %s' % msg, xbmc.LOGINFO)


def log_error(what):
    import traceback
    log('%s:\n%s' % (what, traceback.format_exc()))


def notify(msg, heading=HEADING):
    xbmcgui.Dialog().notification(heading, msg, xbmcgui.NOTIFICATION_INFO, 5000)


BRIDGE_ID = 'plugin.video.s4me.bridge'


def setting(name):
    return xbmcaddon.Addon('plugin.video.s4me.bridge').getSettingBool(name)


def addon_path(*parts):
    return os.path.join(xbmcvfs.translatePath(xbmcaddon.Addon('plugin.video.s4me.bridge').getAddonInfo('path')), *parts)


class busy(object):
    """with busy(): si sta aprendo un video; le righe della home aspettano (righe.py)."""

    PROPERTY = 's4me_ponte.occupato'

    def __enter__(self):
        xbmcgui.Window(10000).setProperty(self.PROPERTY, str(int(time.time())))

    def __exit__(self, *_):
        xbmcgui.Window(10000).clearProperty(self.PROPERTY)

    @classmethod
    def now(cls, limit=180):
        """limit: oltre, il segno e' rimasto da un processo finito male."""
        return recent(cls.PROPERTY, limit)


def recent(name, limit):
    """True se la proprieta' (un orario) e' stata scritta da meno di limit secondi."""
    value = xbmcgui.Window(10000).getProperty(name)
    return value.isdigit() and time.time() - int(value) < limit


# ---------------------------------------------------------------- finestre

KEEP_CLOSED = 4             # secondi
_closed = []                # [(ora, finestra)]


def close_window(win):
    """Chiude una finestra del ponte, ma la tiene in memoria ancora qualche secondo.

    Il servizio di TMDb Helper legge di continuo una proprieta' della finestra in primo piano: se
    nello stesso istante la finestra viene distrutta, Kodi si chiude di colpo. Succedeva
    all'avvio dei video. Chiusa, la finestra non e' piu' in primo piano e nessuno la cerca.
    """
    win.close()
    now = time.time()
    _closed[:] = [(t, w) for t, w in _closed if now - t < KEEP_CLOSED] + [(now, win)]


def release_windows():
    """Alla fine del processo, che distrugge le sue finestre: aspetta quelle appena chiuse."""
    if _closed:
        xbmc.Monitor().waitForAbort(max(0.01, _closed[-1][0] + KEEP_CLOSED - time.time()))


# ---------------------------------------------------------------- file di dati

def read_json(path, default=None):
    try:
        with open(path, encoding='utf-8') as f:
            return json.load(f)
    except (OSError, ValueError):
        return default


def write_json(path, data):
    """Scrive un file accanto e poi lo scambia: chi legge non trova mai un file a meta'."""
    folder = os.path.dirname(path)
    if not os.path.isdir(folder):
        os.makedirs(folder, exist_ok=True)
    tmp = '%s.%d.tmp' % (path, threading.get_ident())
    with open(tmp, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False)
    os.replace(tmp, path)


def data_file(*parts):
    return os.path.join(xbmcvfs.translatePath(DATA), *parts)


# ---------------------------------------------------------------- Stream4Me

_s4me_lock = threading.Lock()
_s4me_loaded = False


def load_s4me():
    """Rende importabili i moduli di Stream4Me, come fa il suo default.py (una volta sola)."""
    global _s4me_loaded
    with _s4me_lock:
        if _s4me_loaded:
            return
        xbmc.translatePath = xbmcvfs.translatePath
        xbmc.validatePath = xbmcvfs.validatePath
        xbmc.makeLegalFilename = xbmcvfs.makeLegalFilename
        sys.path.insert(0, xbmcvfs.translatePath(xbmcaddon.Addon(S4ME_ID).getAddonInfo('path')))
        from platformcode import config
        sys.path.insert(0, xbmcvfs.translatePath(os.path.join(config.get_runtime_path(), 'lib')))
        os.environ['TMPDIR'] = config.get_temp_file('')
        _safe_db()
        _s4me_loaded = True


def _safe_db():
    """Rimanda la chiusura del database di Stream4Me alla fine del processo (close_s4me).

    Stream4Me lo chiude a ogni passaggio, ma se un thread lo chiude mentre un altro lo usa, il
    secondo resta bloccato per sempre e Kodi non riesce piu' a chiudersi. Succedeva a fine video:
    il ponte chiudeva mentre Stream4Me scriveva il minuto raggiunto. I dati sono gia' salvati a
    ogni scrittura. Anche aprire una tabella avviene un thread alla volta.
    """
    import core
    tables = getattr(core, 'nested_dict_sqlite', None)
    if tables is None:
        return
    lock = threading.RLock()

    def missing(self, key):
        with lock:
            if key not in self:
                self[key] = self.default_factory(key)
            return self[key]

    tables.__missing__, tables.close = missing, lambda self: None


def _wait_threads(seconds=15):
    """Aspetta gli altri thread del processo: finche' c'e' un video, piu' qualche secondo."""
    player, monitor = xbmc.Player(), xbmc.Monitor()
    end = time.time() + seconds
    while time.time() < end:
        if not [t for t in threading.enumerate() if t is not threading.current_thread() and not t.daemon]:
            return
        if monitor.abortRequested():
            end = min(end, time.time() + 3)     # Kodi si chiude: dopo 5 secondi uccide il processo
            time.sleep(0.1)
        elif not monitor.waitForAbort(0.2) and player.isPlayingVideo():
            end = time.time() + seconds


def close_s4me():
    """Chiude il database di Stream4Me: ultima cosa da fare, dal thread principale.

    Ogni tabella aperta ha un thread di scrittura che resta in attesa finche' non viene
    chiusa: Kodi aspetta tutti i thread prima di considerare finito un addon, quindi senza
    questa chiusura il ponte restava in memoria fino all'uscita da Kodi (che poi doveva
    ucciderlo, rallentando lo spegnimento). Prima si aspetta il thread di Stream4Me che segue
    il video (vedi _safe_db).
    """
    if 'core' not in sys.modules:
        return
    _wait_threads()
    try:
        from core import db
        while db:
            db.popitem()[1].close()
    except Exception as e:
        log('db close failed: %s' % e)


_CHANNEL_INFO = {}


def channel_info(channel):
    """(nome, logo) del sito."""
    if channel not in _CHANNEL_INFO:
        from core import channeltools
        try:
            params = channeltools.get_channel_parameters(channel) or {}
        except Exception:
            params = {}
        _CHANNEL_INFO[channel] = (params.get('title') or channel, params.get('thumbnail') or '')
    return _CHANNEL_INFO[channel]
