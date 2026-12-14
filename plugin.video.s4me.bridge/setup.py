# -*- coding: utf-8 -*-
"""Configurazione completa su un Kodi pulito ("Configura tutto").

Passi, tutti ripetibili:
  1. controlla Kodi (21 o successivo) e il repository di jurialmunkey;
  2. installa dai repository TMDb Helper, la skin Arctic Zephyr - Reloaded,
     Skin Shortcuts e Trakt (Kodi chiede conferma per ognuno);
  3. copia il player "Stream4Me" in TMDb Helper e lo imposta come predefinito;
  4. scrive la home (menu e widget) per Skin Shortcuts, con la Libreria se e' attiva;
  5. attiva la skin con il menu verticale a sinistra;
  6. scrive advancedsettings.xml (immagini in cache piu' leggere), se non esiste;
  7. la prima volta limita la ricerca ai siti predefiniti (siti.py);
  8. propone l'autorizzazione di Trakt.
Richiede comune.load_s4me() (per i siti).
"""
import json
import os

import xbmc
import xbmcaddon
import xbmcgui
import xbmcvfs

ADDON = xbmcaddon.Addon()
NAME = 'S4Me Ponte'
FILES = os.path.join(xbmcvfs.translatePath(ADDON.getAddonInfo('path')), 'resources', 'setup')
PROFILE = 'special://profile/'

SKIN = 'skin.arctic.zephyr.mod'
TMDBH = 'plugin.video.themoviedb.helper'
JURIAL_REPO = 'repository.jurialmunkey'

# (id, nome mostrato, versione minima)
DEPENDENCIES = [
    (TMDBH, 'TMDb Helper', (6, 0)),
    (SKIN, 'Arctic Zephyr - Reloaded', None),
    ('script.skinshortcuts', 'Skin Shortcuts', None),
    ('script.trakt', 'Trakt', None),
]

# Impostazioni di TMDb Helper: (id, valore, tipo)
TMDBH_SETTINGS = [
    ('default_player_movies', 's4me.json play_movie', 'str'),
    ('default_player_episodes', 's4me.json play_episode', 'str'),
    ('language', 33, 'int'),          # Italiano (it-IT)
    ('artwork_quality', 2, 'int'),    # media: meno RAM per i widget
]

# Opzioni della skin: home a righe con il menu verticale a sinistra
SKIN_BOOLS = [
    'home.vertical',                                 # menu a sinistra, si raggiunge con <-
    'home.modernwidgets',
    'home.vertical.widgets',                         # righe di widget impilate
    'disable.widgets.onback.go.back.to.position.0',  # Indietro porta subito al menu
    'disable.startup.window',                        # niente schermata iniziale di 4 secondi
]
SKIN_BOOLS_OFF = [
    'enable.widgets.onup.go.back.to.last.widget',    # niente giro dalla prima all'ultima riga
]


def log(msg):
    xbmc.log('[s4me.bridge] setup: %s' % msg, xbmc.LOGINFO)


def rpc(method, **params):
    answer = json.loads(xbmc.executeJSONRPC(json.dumps(
        {'jsonrpc': '2.0', 'id': 1, 'method': method, 'params': params})))
    return answer.get('result')


def has_addon(addon_id):
    return xbmc.getCondVisibility('System.HasAddon(%s)' % addon_id)


def addon_version(addon_id):
    details = (rpc('Addons.GetAddonDetails', addonid=addon_id, properties=['version']) or {}).get('addon', {})
    parts = []
    for p in details.get('version', '0').split('~')[0].split('.'):
        try:
            parts.append(int(p))
        except ValueError:
            break
    return tuple(parts)


def kodi_major():
    try:
        return int(xbmc.getInfoLabel('System.BuildVersion').split('.')[0])
    except ValueError:
        return 0


def install(addon_id, label):
    """Chiede a Kodi di installare un addon dai repository e aspetta che compaia."""
    if has_addon(addon_id):
        return True
    log('installing %s' % addon_id)
    xbmc.executebuiltin('InstallAddon(%s)' % addon_id, True)
    monitor = xbmc.Monitor()
    for _ in range(240):                  # fino a 2 minuti
        if has_addon(addon_id):
            rpc('Addons.SetAddonEnabled', addonid=addon_id, enabled=True)
            return True
        if monitor.waitForAbort(0.5):
            return False
    xbmcgui.Dialog().ok(NAME, '%s non e\' stato installato.[CR]Installalo da Add-on > Installa da repository e '
                              'riavvia "Configura tutto".' % label)
    return False


def copy(name, dest_dir, dest_name=None):
    xbmcvfs.mkdirs(dest_dir)
    dest = dest_dir.rstrip('/') + '/' + (dest_name or name)
    ok = xbmcvfs.copy(os.path.join(FILES, name), dest)
    log('copy %s -> %s: %s' % (name, dest, ok))
    return ok


def set_tmdbh_settings():
    tmdbh = xbmcaddon.Addon(TMDBH)
    for key, value, kind in TMDBH_SETTINGS:
        try:
            if kind == 'int':
                tmdbh.setSettingInt(key, value)
            else:
                tmdbh.setSettingString(key, value)
        except Exception:                 # impostazione di vecchio tipo
            tmdbh.setSetting(key, str(value))


def write_home():
    folder = PROFILE + 'addon_data/script.skinshortcuts/'
    for name in ('mainmenu.DATA.xml', SKIN + '.properties'):
        dest = folder + name
        if xbmcvfs.exists(dest) and not xbmcvfs.exists(dest + '.bak'):
            xbmcvfs.copy(dest, dest + '.bak')   # la prima volta conserva la home precedente
        copy(name, folder)
    xbmcvfs.delete(folder + SKIN + '.hash')     # la skin ricostruisce la home
    import libreria                             # i file hanno la voce Libreria: resta solo se attiva
    libreria.apply_menu(libreria.enabled(), log)


def confirm_skin_change(monitor):
    """Kodi chiede "Mantenere questa skin?" e, senza risposta, torna alla skin precedente.

    La domanda arriva qualche secondo dopo il caricamento della skin (sulla TV di prova ~3 s):
    si aspetta fino a 30 s e si risponde si' (pulsante 11 della finestra yes/no).
    """
    for _ in range(120):
        if xbmc.getCondVisibility('Window.IsActive(yesnodialog)'):
            monitor.waitForAbort(0.5)
            xbmc.executebuiltin('SendClick(yesnodialog,11)')
            log('skin change confirmed')
            return True
        if monitor.waitForAbort(0.25):
            break
    return False


def activate_skin():
    """Attiva la skin: True se e' stata appena cambiata, False se era gia' attiva, None se non ci riesce."""
    monitor = xbmc.Monitor()
    changed = False
    if xbmc.getSkinDir() != SKIN:
        rpc('Settings.SetSettingValue', setting='lookandfeel.skin', value=SKIN)
        confirm_skin_change(monitor)
        monitor.waitForAbort(2)
        changed = True
    if xbmc.getSkinDir() != SKIN:
        return None
    for name in SKIN_BOOLS:
        xbmc.executebuiltin('Skin.SetBool(%s)' % name)
    for name in SKIN_BOOLS_OFF:
        xbmc.executebuiltin('Skin.Reset(%s)' % name)
    return changed


def write_advancedsettings():
    dest = PROFILE + 'advancedsettings.xml'
    if xbmcvfs.exists(dest):
        return False
    return copy('advancedsettings.xml', PROFILE)


def run():
    dialog = xbmcgui.Dialog()
    if kodi_major() < 21:
        dialog.ok(NAME, 'Serve Kodi 21 "Omega" o successivo (hai %s).' % xbmc.getInfoLabel('System.BuildVersion'))
        return
    if not has_addon(JURIAL_REPO):
        dialog.ok(NAME, 'Manca il repository di jurialmunkey (serve per TMDb Helper 6).[CR]'
                        'Installalo dallo zip come spiegato nella guida, poi riapri "Configura tutto".')
        return
    if not dialog.yesno(NAME, 'Installo TMDb Helper, skin, Skin Shortcuts e Trakt e imposto home e player. '
                              'La home attuale viene sostituita (copia in .bak). Procedo?'):
        return

    for addon_id, label, minimum in DEPENDENCIES:
        if not install(addon_id, label):
            return
        if minimum and addon_version(addon_id) < minimum:
            dialog.ok(NAME, '%s e\' alla versione %s: serve almeno la %s.[CR]Aggiornalo dal repository di '
                            'jurialmunkey (Add-on > menu > Controlla aggiornamenti) e riprova.'
                      % (label, '.'.join(map(str, addon_version(addon_id))), '.'.join(map(str, minimum))))
            return

    notes = []
    import siti
    if siti.apply_defaults(log):
        notes.append('Ricerca su %s (si cambia in Impostazioni del ponte).' % siti.DEFAULT_NAMES)
    copy('s4me.json', PROFILE + 'addon_data/%s/players/' % TMDBH)
    set_tmdbh_settings()
    write_home()
    if write_advancedsettings():
        notes.append('advancedsettings.xml scritto: vale dal prossimo riavvio di Kodi.')
    else:
        notes.append('advancedsettings.xml esisteva gia\': non l\'ho toccato.')
    changed = activate_skin()
    if changed is None:
        notes.append('Non sono riuscito ad attivare la skin: scegli "Arctic Zephyr - Reloaded" in '
                     'Impostazioni > Interfaccia > Skin e riapri "Configura tutto".')
    elif not changed:
        xbmc.executebuiltin('ReloadSkin()')      # skin gia' attiva: ricostruisce la home nuova
    log('done: %s' % notes)

    if dialog.yesno(NAME, 'Fatto. ' + ' '.join(notes) +
                    '[CR][CR]Collego Trakt adesso? Servono due codici da inserire su trakt.tv/activate.'):
        authorize_trakt()


def authorize_trakt():
    """Due autorizzazioni: TMDb Helper (liste e consigliati) e Trakt (registra cosa guardi)."""
    xbmc.executebuiltin('RunScript(script.module.tmdbhelper.sync.trakt,action=authenticate)')
    # TMDb Helper mostra il codice in una finestra di avanzamento (fino a ~10 minuti):
    # la seconda autorizzazione parte quando quella finestra e l'eventuale messaggio finale si chiudono.
    monitor = xbmc.Monitor()
    waiting = ('Window.IsActive(progressdialog)', 'Window.IsActive(okdialog)', 'Window.IsActive(yesnodialog)')
    for _ in range(10):                   # la finestra compare dopo qualche secondo
        if any(xbmc.getCondVisibility(w) for w in waiting) or monitor.waitForAbort(1):
            break
    for _ in range(900):
        if not any(xbmc.getCondVisibility(w) for w in waiting) or monitor.waitForAbort(1):
            break
    monitor.waitForAbort(1)
    xbmc.executebuiltin('RunScript(script.trakt,action=auth_info)')
