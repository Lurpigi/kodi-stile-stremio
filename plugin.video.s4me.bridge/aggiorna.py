# -*- coding: utf-8 -*-
"""Aggiornamento del ponte dalle release di GitHub.

All'avvio di Kodi (service.py) o dalle impostazioni ("Controlla adesso"):
  1. legge l'ultima release di REPO dall'API di GitHub;
  2. se la versione e' piu' nuova di quella installata scarica lo zip dell'addon e il suo
     file .sha256 (lo zip senza checksum o con checksum diverso viene scartato);
  3. estrae lo zip in una cartella accanto all'addon e la scambia con quella installata
     (in caso di errore rimette la vecchia), poi chiede a Kodi di rileggere gli addon.
Le funzioni senza "kodi" nel nome non usano moduli di Kodi: si possono provare sul PC.
"""
import hashlib
import json
import os
import re
import shutil
import zipfile
from urllib.request import Request, urlopen

REPO = 'Lurpigi/kodi-stile-stremio'
ADDON_ID = 'plugin.video.s4me.bridge'
API_LATEST = 'https://api.github.com/repos/%s/releases/latest' % REPO


def parse_version(text):
    """'v0.5.0' -> (0, 5, 0); le parti non numeriche finali vengono ignorate."""
    parts = []
    for piece in re.sub(r'^[vV]', '', text or '').split('.'):
        m = re.match(r'\d+', piece)
        if not m:
            break
        parts.append(int(m.group(0)))
    return tuple(parts)


def http_get(url, user_agent, timeout=20):
    req = Request(url, headers={'User-Agent': user_agent, 'Accept': 'application/vnd.github+json'})
    with urlopen(req, timeout=timeout) as answer:
        return answer.read()


def latest_release(user_agent):
    """(versione, url dello zip, url del .sha256) dell'ultima release, o None se manca lo zip."""
    release = json.loads(http_get(API_LATEST, user_agent).decode('utf-8'))
    assets = {a.get('name', ''): a.get('browser_download_url') for a in release.get('assets') or []}
    zips = [n for n in assets if n.startswith(ADDON_ID + '-') and n.endswith('.zip')]
    if not zips:
        return None
    name = zips[0]
    return parse_version(release.get('tag_name', '')), assets[name], assets.get(name + '.sha256')


def download_verified(zip_url, sha_url, dest, user_agent):
    if not sha_url:
        raise ValueError('la release non ha il file .sha256')
    expected = http_get(sha_url, user_agent).decode('utf-8').split()[0].lower()
    data = http_get(zip_url, user_agent, timeout=60)
    if hashlib.sha256(data).hexdigest() != expected:
        raise ValueError('checksum dello zip diverso da quello pubblicato')
    with open(dest, 'wb') as f:
        f.write(data)


def install_zip(zip_path, addons_dir):
    """Sostituisce addons_dir/ADDON_ID con il contenuto dello zip, in modo reversibile."""
    staging = os.path.join(addons_dir, '.%s.new' % ADDON_ID)
    backup = os.path.join(addons_dir, '.%s.old' % ADDON_ID)
    target = os.path.join(addons_dir, ADDON_ID)
    for leftover in (staging, backup):
        shutil.rmtree(leftover, ignore_errors=True)
    with zipfile.ZipFile(zip_path) as z:
        for name in z.namelist():
            parts = name.replace('\\', '/').split('/')
            if parts[0] != ADDON_ID or '..' in parts or name.startswith('/'):
                raise ValueError('percorso non valido nello zip: %s' % name)
        z.extractall(staging)
    new = os.path.join(staging, ADDON_ID)
    with open(os.path.join(new, 'addon.xml'), encoding='utf-8') as f:
        if 'id="%s"' % ADDON_ID not in f.read():
            raise ValueError('lo zip non contiene %s' % ADDON_ID)
    os.rename(target, backup)
    try:
        os.rename(new, target)
    except OSError:
        os.rename(backup, target)
        raise
    shutil.rmtree(backup, ignore_errors=True)
    shutil.rmtree(staging, ignore_errors=True)


def check_and_install(installed, addons_dir, temp_dir, user_agent, log):
    """Ritorna ('updated', versione), ('current', versione) o ('none', None)."""
    found = latest_release(user_agent)
    if not found:
        log('update: no zip in latest release')
        return 'none', None
    version, zip_url, sha_url = found
    if version <= installed:
        return 'current', version
    zip_path = os.path.join(temp_dir, '%s-update.zip' % ADDON_ID)
    download_verified(zip_url, sha_url, zip_path, user_agent)
    try:
        install_zip(zip_path, addons_dir)
    finally:
        os.remove(zip_path)
    return 'updated', version


# ---------------------------------------------------------------- Kodi

def run_kodi(interactive):
    import xbmc
    import xbmcaddon
    import xbmcgui
    import xbmcvfs

    def log(msg):
        xbmc.log('[s4me.bridge] %s' % msg, xbmc.LOGINFO)

    current = xbmcaddon.Addon(ADDON_ID).getAddonInfo('version')
    installed = parse_version(current)
    dialog = xbmcgui.Dialog()
    try:
        state, version = check_and_install(
            installed, xbmcvfs.translatePath('special://home/addons/'), xbmcvfs.translatePath('special://temp/'),
            'S4Me-Ponte/%s' % current, log)
    except Exception as e:      # rete assente, repo privata (404), zip non valido...
        log('update check failed: %s' % e)
        if interactive:
            reason = ('la repository %s non e\' pubblica o non ha release' % REPO
                      if getattr(e, 'code', None) == 404 else str(e))
            dialog.ok('S4Me Ponte', 'Non riesco a controllare gli aggiornamenti:[CR]%s' % reason)
        return
    pretty = '.'.join(map(str, version or ()))
    log('update check: %s %s (installed %s)' % (state, pretty, current))
    if state == 'updated':
        xbmc.executebuiltin('UpdateLocalAddons')
        dialog.notification('S4Me Ponte', 'Aggiornato alla versione %s' % pretty, xbmcgui.NOTIFICATION_INFO, 6000)
    elif interactive:
        dialog.ok('S4Me Ponte', 'Hai gia\' l\'ultima versione (%s).' % current)
