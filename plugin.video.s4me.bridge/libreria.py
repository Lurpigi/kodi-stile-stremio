# -*- coding: utf-8 -*-
"""Libreria: la videoteca di Stream4Me nella home.

- voce "Libreria" nel menu, tra Anime e Cerca: si mette e si toglie dalle impostazioni del
  ponte (impostazione show_library). Il servizio (service.py) chiama sync() quando le
  impostazioni cambiano: la voce viene aggiunta o tolta nella home attuale, senza rifarla,
  quindi le modifiche fatte a mano al menu restano;
- righe "Serie TV" e "Film" con i titoli salvati nella videoteca (render, mode=libreria).
  Kodi tiene in memoria una riga finche' il suo indirizzo non cambia: l'indirizzo contiene
  la proprieta' REVISION, che il servizio cambia quando cambia il contenuto della videoteca
  (watch), anche se il titolo e' stato aggiunto o tolto da Stream4Me;
- "Aggiungi alla libreria di Stream4Me" nel menu contestuale dei titoli di TMDb Helper
  (contesto.py -> main.add_to_library). Si toglie un titolo dal suo menu contestuale nella
  riga della Libreria, che e' quello di Stream4Me.

La videoteca resta quella di Stream4Me: quello che si aggiunge dal suo menu compare qui, e
quello che si aggiunge da qui compare nel suo menu Videoteca.
"""
import json
import os
import xml.etree.ElementTree as ET

import xbmc
import xbmcaddon
import xbmcgui
import xbmcvfs

MENU_ID = 'libreria'
BEFORE = 'cerca'                      # la voce va prima di Cerca, quindi dopo Anime
SKIN = 'skin.arctic.zephyr.mod'
FOLDER = 'special://profile/addon_data/script.skinshortcuts/'
PROPERTY = 's4me_ponte.libreria'      # letta dal menu contestuale (addon.xml)
REVISION = 's4me_ponte.libreria.v'    # nell'indirizzo delle righe (tools/genera_home.py)
KINDS = {'serie': 'list_tvshows', 'film': 'list_movies'}


def setup_file(name):
    path = xbmcvfs.translatePath(xbmcaddon.Addon().getAddonInfo('path'))
    return os.path.join(path, 'resources', 'setup', name)


def enabled():
    return xbmcaddon.Addon().getSettingBool('show_library')


def set_window_property(on):
    if on:
        xbmcgui.Window(10000).setProperty(PROPERTY, 'true')
    else:
        xbmcgui.Window(10000).clearProperty(PROPERTY)


def _shortcuts(root):
    return [sc for sc in root.findall('shortcut') if (sc.findtext('defaultID') or '') == MENU_ID]


def apply_menu(show, log):
    """Mette o toglie la voce nella home attuale.

    True se la home e' cambiata, False se era gia' cosi', None se la home non e' quella
    del ponte (mai eseguito "Configura tutto").
    """
    data = xbmcvfs.translatePath(FOLDER + 'mainmenu.DATA.xml')
    props_path = xbmcvfs.translatePath(FOLDER + SKIN + '.properties')
    if not os.path.exists(data):
        return None
    tree = ET.parse(data)
    root = tree.getroot()
    current = _shortcuts(root)
    try:
        with open(props_path, encoding='utf-8') as f:
            props = json.load(f)
    except (OSError, ValueError):
        props = []
    if show and not current:
        entry = _shortcuts(ET.parse(setup_file('mainmenu.DATA.xml')).getroot())[0]
        ids = [sc.findtext('defaultID') for sc in root.findall('shortcut')]
        position = ids.index(BEFORE) if BEFORE in ids else ids.index('10004') if '10004' in ids else len(ids)
        root.insert(position, entry)
        with open(setup_file(SKIN + '.properties'), encoding='utf-8') as f:
            wanted = [p for p in json.load(f) if p[0] == 'mainmenu' and p[1] == MENU_ID]
        have = set((p[1], p[2]) for p in props if len(p) > 2 and p[0] == 'mainmenu')
        props += [p for p in wanted if (p[1], p[2]) not in have]
    elif not show and current:
        for sc in current:
            root.remove(sc)
        props = [p for p in props if not (len(p) > 1 and p[0] == 'mainmenu' and p[1] == MENU_ID)]
    else:
        return False
    ET.indent(root, '\t')
    tree.write(data, encoding='utf-8')
    with open(props_path, 'w', encoding='utf-8', newline='\n') as f:
        json.dump(props, f, indent=4, ensure_ascii=False)
    xbmcvfs.delete(FOLDER + SKIN + '.hash')      # la skin ricostruisce la home
    log('libreria: menu entry %s' % ('added' if show else 'removed'))
    return True


def sync(log):
    """Allinea menu e menu contestuale all'impostazione (chiamata dal servizio)."""
    show = enabled()
    set_window_property(show)
    changed = apply_menu(show, log)
    if changed:
        xbmc.executebuiltin('ReloadSkin()')
        xbmcgui.Dialog().notification('S4Me Ponte', 'Libreria %s nel menu' % ('aggiunta' if show else 'tolta'),
                                      xbmcgui.NOTIFICATION_INFO, 4000)
    elif changed is None and show:
        xbmcgui.Dialog().notification('S4Me Ponte', 'Esegui prima "Configura tutto"',
                                      xbmcgui.NOTIFICATION_WARNING, 5000)


def signature():
    """Impronta dei titoli nella videoteca di Stream4Me (nomi delle cartelle di serie e film)."""
    import hashlib
    s4me = xbmcaddon.Addon('plugin.video.s4me')
    root = s4me.getSetting('videolibrarypath').rstrip('/\\')
    names = []
    for key in ('folder_tvshows', 'folder_movies'):
        folders, _ = xbmcvfs.listdir('%s/%s/' % (root, s4me.getSetting(key)))
        names.append('|'.join(sorted(folders)))
    return hashlib.md5('\n'.join(names).encode('utf-8')).hexdigest()[:10]


def watch():
    """Se la videoteca e' cambiata, cambia REVISION: le righe della Libreria si ricaricano."""
    if not enabled():
        return
    value = signature()
    home = xbmcgui.Window(10000)
    if home.getProperty(REVISION) != value:
        home.setProperty(REVISION, value)


EMPTY = {'serie': 'Nessuna serie nella libreria', 'film': 'Nessun film nella libreria'}
HELP = ('Tieni premuto OK su un film o una serie (nei menu Film, Serie TV e Anime) e scegli '
        '"Aggiungi alla libreria di Stream4Me". Per togliere un titolo fai lo stesso qui, '
        'nella Libreria. Vale anche "Aggiungi alla videoteca" dentro Stream4Me.')


def add_placeholder(kind, handle):
    import xbmcplugin
    icon = os.path.join(xbmcvfs.translatePath(xbmcaddon.Addon().getAddonInfo('path')), 'icon.png')
    li = xbmcgui.ListItem(EMPTY[kind])
    li.setArt({'icon': icon, 'thumb': icon, 'poster': icon})
    li.getVideoInfoTag().setPlot(HELP)
    li.setProperty('IsPlayable', 'false')
    xbmcplugin.addDirectoryItem(handle, 'plugin://plugin.video.s4me.bridge/?mode=libreria_aiuto', li, isFolder=False)


def show_help():
    xbmcgui.Dialog().ok('Libreria', HELP)


def render(kind, handle, shrink_item, log):
    """Riga della Libreria: i titoli salvati nella videoteca di Stream4Me.

    Usa le funzioni della videoteca di Stream4Me e lascia disegnare la lista a Stream4Me:
    aprire un titolo o usare il suo menu contestuale (togli, segna come visto...) e' come
    farlo dal menu Videoteca. Le voci "Aggiorna videoteca" e "Configura" restano fuori.
    Niente cache: la videoteca e' sul disco e si legge in un attimo.

    Una riga vuota resta nascosta e la skin non la ricarica piu' (Kodi aggiorna solo le righe
    visibili): senza titoli la riga mostra una casella che spiega come aggiungerne.
    """
    import sys
    import xbmcplugin
    from core.item import Item
    from platformcode import platformtools
    action = KINDS[kind]
    parent = Item(channel='videolibrary', action=action)
    module = platformtools.channelImport('videolibrary')
    itemlist = [it for it in getattr(module, action)(parent) or [] if it.nfo]
    log('libreria %s: %d titles' % (kind, len(itemlist)))
    if not itemlist:
        add_placeholder(kind, handle)
        xbmcplugin.endOfDirectory(handle, succeeded=True)
        return
    for it in itemlist:
        shrink_item(it)
        # Stream4Me segna con un pallino le serie che non cerca nuovi episodi: sotto un poster e' rumore
        it.title = it.title.replace(' [B]\u2022[/B]', '')
    sys.argv[0] = 'plugin://plugin.video.s4me/'   # i link degli elementi vanno a S4Me
    platformtools.render_items(itemlist, parent)
