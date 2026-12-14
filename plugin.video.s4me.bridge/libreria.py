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
  (contesto.py -> principale.add_to_library). Si toglie un titolo dal suo menu contestuale nella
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
    """Impronta della videoteca di Stream4Me: titoli presenti e, se e' sul disco della TV, data
    delle loro schede .nfo (cambiano anche quando un titolo viene segnato come visto)."""
    import hashlib
    s4me = xbmcaddon.Addon('plugin.video.s4me')
    root = s4me.getSetting('videolibrarypath').rstrip('/\\')
    local = xbmcvfs.translatePath(root)
    names = [s4me.getAddonInfo('version')]
    for key in ('folder_tvshows', 'folder_movies'):
        folder = s4me.getSetting(key)
        titles, _ = xbmcvfs.listdir('%s/%s/' % (root, folder))
        for title in sorted(titles):
            stamp = ''
            if os.path.isdir(local):
                path = os.path.join(local, folder, title)
                stamp = max([f.stat().st_mtime for f in os.scandir(path) if f.name.endswith('.nfo')] or [0])
            names.append('%s|%s|%s' % (key, title, stamp))
    return hashlib.md5('\n'.join(names).encode('utf-8')).hexdigest()[:10]


def watch():
    """Se la videoteca e' cambiata, cambia REVISION: le righe della Libreria si ricaricano.

    Dopo l'avvio REVISION e' vuota e le righe mostrano la loro copia: se e' ancora buona non si
    tocca niente, altrimenti si ricaricherebbero per nulla.
    """
    if not enabled():
        return
    value = signature()
    home = xbmcgui.Window(10000)
    current = home.getProperty(REVISION)
    if current == value:
        return
    if not current:
        import disegna
        stamps = [(disegna.read_copy('libreria_' + kind) or {}).get('stamp') for kind in KINDS]
        if all(s == value for s in stamps):
            return
    home.setProperty(REVISION, value)


EMPTY = {'serie': 'Nessuna serie nella libreria', 'film': 'Nessun film nella libreria'}
HELP = ('Tieni premuto OK su un film o una serie (nei menu Film, Serie TV e Anime) e scegli '
        '"Aggiungi alla libreria di Stream4Me". Per togliere un titolo fai lo stesso qui, '
        'nella Libreria. Vale anche "Aggiungi alla videoteca" dentro Stream4Me.')


def placeholder(kind):
    """Casella che spiega come aggiungere titoli, nel formato di disegna.draw."""
    icon = os.path.join(xbmcvfs.translatePath(xbmcaddon.Addon().getAddonInfo('path')), 'icon.png')
    return {'label': EMPTY[kind], 'url': 'plugin://plugin.video.s4me.bridge/?mode=libreria_aiuto',
            'art': {'icon': icon, 'thumb': icon, 'poster': icon}, 'info': {'title': EMPTY[kind], 'plot': HELP}}


def show_help():
    xbmcgui.Dialog().ok('Libreria', HELP)


def render(kind, handle):
    """Riga della Libreria: i titoli salvati nella videoteca di Stream4Me.

    L'elenco lo fa Stream4Me, ma caricarlo costa 4-6 secondi su una TV lenta e la home chiede le
    righe a ogni ritorno: se ne tiene una copia (disegna.py), rifatta qui quando cambia
    signature(). Gli indirizzi sono quelli di Stream4Me: aprire un titolo o usare il suo menu contestuale (togli, segna come
    visto...) e' come farlo dal menu Videoteca.

    Una riga vuota resta nascosta e la skin non la ricarica piu' (Kodi aggiorna solo le righe
    visibili): senza titoli la riga mostra una casella che spiega come aggiungerne.
    """
    import comune
    import disegna
    import righe
    stamp = signature()
    saved = disegna.read_copy('libreria_' + kind) or {}
    if saved.get('stamp') == stamp:
        items = saved['items']
    else:
        items = righe.keep('libreria_' + kind, fetch(kind) or [placeholder(kind)], stamp=stamp)
    comune.log('libreria %s: %d items' % (kind, len(items)))
    disegna.draw(items, handle)


def fetch(kind):
    """I titoli della videoteca, nel formato di disegna.draw."""
    import comune
    import righe
    comune.load_s4me()
    from core.item import Item
    from platformcode import platformtools, shortcuts
    parent = Item(channel='videolibrary', action=KINDS[kind])
    module = platformtools.channelImport('videolibrary')
    common = [list(c) for c in shortcuts.context()]
    items = []
    for it in getattr(module, parent.action)(parent) or []:
        if not it.nfo:                      # "Aggiorna videoteca" e "Configura"
            continue
        righe.shrink_item(it)
        # Stream4Me segna con un pallino le serie che non cerca nuovi episodi: sotto un poster e' rumore
        it.title = it.title.replace(' [B]\u2022[/B]', '')
        url, info = it.tourl(), it.infoLabels
        art = {'poster': it.thumbnail, 'thumb': it.thumbnail, 'icon': it.thumbnail, 'fanart': it.fanart}
        art.update((k, info.get(k)) for k in ('landscape', 'clearlogo', 'clearart', 'banner'))
        items.append({
            'label': it.title, 'url': comune.S4ME + '?' + url, 'folder': it.action not in ('play', 'findvideos', ''),
            'art': {k: v for k, v in art.items() if v},
            'menu': common + [list(c) for c in platformtools.set_context_commands(it, url, parent)],
            'info': {'type': it.contentType, 'tmdb': info.get('tmdb_id'), 'title': it.title, 'plot': info.get('plot'),
                     'year': righe.number(info.get('year')), 'rating': righe.number(info.get('rating')),
                     'playcount': info.get('playcount'), 'show': it.title if kind == 'serie' else ''}})
    return items
