# -*- coding: utf-8 -*-
"""Porta la home creata dalle versioni precedenti alle righe veloci (righe.py).

Si cambiano solo le righe e le voci scritte da "Configura tutto", riconosciute dal loro
indirizzo: quello che l'utente ha aggiunto o spostato resta com'e'. Toglie anche la schermata
iniziale della skin, se non e' usata per un video. Si fa una volta sola.
"""
import json
import os
from urllib.parse import parse_qsl

import xbmc
import xbmcaddon
import xbmcgui
import xbmcvfs

import comune
import righe

SKIN = 'skin.arctic.zephyr.mod'
FOLDER = 'special://profile/addon_data/script.skinshortcuts/'
OLD_SEARCH = 'ActivateWindow(Videos,"plugin://plugin.video.themoviedb.helper/?info=dir_multisearch",return)'
NEW_SEARCH = 'RunPlugin(plugin://plugin.video.s4me.bridge/?mode=cerca)'
DONE = 'rows_migrated'


def new_path(old):
    """Indirizzo della riga veloce che corrisponde a una riga di prima, o None."""
    base, _, query = old.partition('?')
    params = dict(parse_qsl(query))
    if base == comune.TMDBH:
        for row, spec in righe.ROWS.items():
            if spec.get('tmdbh') == params:
                return righe.row_path(row)
    if base == comune.BRIDGE and params.get('mode') == 'lista':
        row = righe.old_list(params.get('item', ''))
        return righe.row_path(row) if row else None
    return None


def migrate():
    """True se la home e' cambiata."""
    addon = xbmcaddon.Addon()
    if addon.getSettingBool(DONE):
        return False
    props_path = xbmcvfs.translatePath(FOLDER + SKIN + '.properties')
    data_path = xbmcvfs.translatePath(FOLDER + 'mainmenu.DATA.xml')
    props = comune.read_json(props_path)
    if not props or not os.path.exists(data_path):
        return False                          # "Configura tutto" non e' ancora stato eseguito
    count = 0
    for p in props:
        if len(p) > 3 and p[0] == 'mainmenu' and p[2].startswith('widgetPath'):
            path = new_path(p[3])
            if path:
                p[3], count = path, count + 1
    with open(data_path, encoding='utf-8') as f:
        data = f.read()
    menu = data.replace(escape(OLD_SEARCH), escape(NEW_SEARCH)).replace(OLD_SEARCH, NEW_SEARCH)
    if count or menu != data:
        for path in (props_path, data_path):
            xbmcvfs.copy(path, path + '.prima-0.7')
        with open(props_path, 'w', encoding='utf-8', newline='\n') as f:
            json.dump(props, f, indent=4, ensure_ascii=False)
        with open(data_path, 'w', encoding='utf-8', newline='\n') as f:
            f.write(menu)
        xbmcvfs.delete(FOLDER + SKIN + '.hash')         # la skin ricostruisce la home
    if xbmc.getSkinDir() == SKIN and not xbmc.getInfoLabel('Skin.String(StartupPlaylist)'):
        xbmc.executebuiltin('Skin.SetBool(disable.startup.window)')     # 4 secondi in meno all'avvio
    addon.setSettingBool(DONE, True)
    comune.log('home: %d rows moved to the bridge, search changed=%s' % (count, menu != data))
    return bool(count or menu != data)


def escape(text):
    return text.replace('&', '&amp;').replace('"', '&quot;')


def reload_skin():
    if xbmc.getSkinDir() == SKIN:
        xbmc.executebuiltin('ReloadSkin()')
        xbmcgui.Dialog().notification('S4Me Ponte', 'Home aggiornata: righe piu\' veloci',
                                      xbmcgui.NOTIFICATION_INFO, 5000)
