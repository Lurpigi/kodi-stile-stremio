# -*- coding: utf-8 -*-
"""Genera menu principale e widget per Arctic Zephyr Mod (script.skinshortcuts).

Uso: python tools/genera_home.py [cartella_output]
Produce mainmenu.DATA.xml e skin.arctic.zephyr.mod.properties. Di default li scrive in
plugin.video.s4me.bridge/resources/setup/, da dove "Configura tutto" del ponte li copia in
userdata/addon_data/script.skinshortcuts/ (cancellando skin.arctic.zephyr.mod.hash
perche' la skin ricostruisca la home).
"""
import json
import os
import sys
import xml.etree.ElementTree as ET
from urllib.parse import quote

TMDBH = 'plugin://plugin.video.themoviedb.helper/?info='
S4ME = 'plugin://plugin.video.s4me/'
BRIDGE = 'plugin://plugin.video.s4me.bridge/'

# Liste di Stream4Me (elementi del menu del canale, codificati da S4Me stesso).
# Ricavate con Files.GetDirectory su ?channel=<canale>&action=mainlist.
# Passano dal ponte (mode=lista), che riduce le immagini: S4Me usa immagini TMDB
# "original" (fino al 4K) che su una TV da 1 GB di RAM fanno chiudere Kodi.
with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 's4me_liste.json'), encoding='utf-8') as _f:
    _RAW = json.load(_f)
S4ME_LISTS = {k: 'plugin://plugin.video.s4me.bridge/?mode=lista&item=' + quote(v.split('?', 1)[1], safe='')
              for k, v in _RAW.items()}


def tmdbh(info):
    return TMDBH + info


# Anime = serie giapponesi. Il genere "Animation" non basta: comprende anche I Simpson o Arcane.
# TMDb Helper accetta un solo filtro e una sola esclusione per lista, quindi si divide per paese:
# la riga Anime tiene le serie giapponesi, la riga Serie TV le esclude, e ogni serie finisce in una
# sola delle due. Il paese e' "Japan" in Continua a guardare e "JP" in altre liste: si filtra su
# entrambi (TMDb Helper separa i valori con " / ", e confronta con "contiene", senza maiuscole).
_GIAPPONE = quote('Japan / JP', safe='')
SOLO_ANIME = '&filter_key=country&filter_value=' + _GIAPPONE
SENZA_ANIME = '&exclude_key=country&exclude_value=' + _GIAPPONE


# Kodi ricarica una riga solo quando cambia il suo indirizzo: il servizio del ponte cambia questa
# proprieta' quando cambia la videoteca di Stream4Me (plugin.video.s4me.bridge/libreria.py).
LIBRERIA_V = '&v=$INFO[Window(Home).Property(s4me_ponte.libreria.v)]'


# (etichetta, labelID, azione, icona, [(nome widget, tipo, percorso), ...])
MENU = [
    ('Film', 'film', 'ActivateWindow(Videos,"%s",return)' % tmdbh('dir_movie'), 'film.png', [
        # Con 1 GB di RAM, 6 widget pieni facevano chiudere Kodi: massimo 5 per voce,
        # di cui i personali spesso vuoti (e quindi non caricati).
        # I widget personali di Trakt stanno in cima: finche' l'account non ha cronologia
        # sono vuoti e la skin li salta; si riempiono da soli quando Trakt sa cosa guardi.
        ('Continua a guardare', 'movies', tmdbh('sync_ondeck&tmdb_type=movie')),
        ('Consigliati per te', 'movies', tmdbh('trakt_recommendations&tmdb_type=movie')),
        ('Di tendenza', 'movies', tmdbh('trakt_trending&tmdb_type=movie')),
        ('StreamingCommunity - Aggiunti di recente', 'movies', S4ME_LISTS['sc_film_recenti']),
        ('I più visti della settimana', 'movies', tmdbh('trakt_mostviewers&tmdb_type=movie')),
    ]),
    ('Serie TV', 'serietv', 'ActivateWindow(Videos,"%s",return)' % tmdbh('dir_tv'), 'tv.png', [
        ('Continua a guardare', 'episodes', tmdbh('sync_ondeck&tmdb_type=tv' + SENZA_ANIME)),
        ('Prossimi episodi', 'episodes', tmdbh('sync_nextepisodes&tmdb_type=tv' + SENZA_ANIME)),
        ('Consigliate per te', 'tvshows', tmdbh('trakt_recommendations&tmdb_type=tv')),
        ('Di tendenza', 'tvshows', tmdbh('trakt_trending&tmdb_type=tv')),
        ('StreamingCommunity - Aggiunti di recente', 'tvshows', S4ME_LISTS['sc_serie_recenti']),
    ]),
    ('Anime', 'anime', 'ActivateWindow(Videos,"%s?channel=animeunity&action=mainlist",return)' % S4ME, 'tv.png', [
        ('Continua a guardare', 'episodes', tmdbh('sync_ondeck&tmdb_type=tv' + SOLO_ANIME)),
        ('Prossimi episodi', 'episodes', tmdbh('sync_nextepisodes&tmdb_type=tv' + SOLO_ANIME)),
        ('AnimeUnity - Ultimi episodi', 'episodes', S4ME_LISTS['animeunity_ultimi']),
    ]),
    # La voce Libreria e' nei file, ma "Configura tutto" la lascia solo se e' attiva nelle
    # impostazioni del ponte, che la mettono e la tolgono (plugin.video.s4me.bridge/libreria.py).
    ('Libreria', 'libreria', 'ActivateWindow(Videos,"%s?channel=videolibrary&action=mainlist",return)' % S4ME,
     'bookmarks.png', [
        ('Serie TV', 'tvshows', BRIDGE + '?mode=libreria&tipo=serie' + LIBRERIA_V),
        ('Film', 'movies', BRIDGE + '?mode=libreria&tipo=film' + LIBRERIA_V),
    ]),
    ('Cerca', 'cerca', 'ActivateWindow(Videos,"%s",return)' % tmdbh('dir_multisearch'), 'video-addons.png', []),
    ('Stream4Me', 'plugin.video.s4me', 'ActivateWindow(Videos,"%s",return)' % S4ME, 'video-addons.png', []),
]
FIXED = [  # voci di sistema della skin, invariate
    ('10004', 'settings', 'ActivateWindow(Settings)', 'settings.png'),
    ('33060', 'power', 'ActivateWindow(shutdownmenu)', 'power.png'),
]


def build(out_dir):
    root = ET.Element('shortcuts')
    props = []
    for label, label_id, action, icon, widgets in MENU:
        sc = ET.SubElement(root, 'shortcut')
        ET.SubElement(sc, 'defaultID').text = label_id
        ET.SubElement(sc, 'label').text = label
        ET.SubElement(sc, 'label2').text = 'Custom item'
        ET.SubElement(sc, 'icon').text = 'special://skin/extras/icons/' + icon
        ET.SubElement(sc, 'thumb')
        ET.SubElement(sc, 'action').text = action
        props.append(['mainmenu', label_id, 'icon', 'special://skin/extras/icons/' + icon])
        for n, (name, wtype, path) in enumerate(widgets, start=1):
            suffix = '' if n == 1 else '.%d' % n
            for key, value in (('widget', 'Addon'), ('widgetName', name), ('widgetType', wtype),
                               ('widgetTarget', 'videos'), ('widgetPath', path)):
                props.append(['mainmenu', label_id, key + suffix, value])
            if n > 1:  # la skin mostra i widget .2-.6 solo se abilitati
                props.append(['mainmenu', label_id, 'widgetEnable' + suffix, 'yes'])
    for label, label_id, action, icon in FIXED:
        sc = ET.SubElement(root, 'shortcut')
        ET.SubElement(sc, 'defaultID').text = label_id
        ET.SubElement(sc, 'label').text = label
        ET.SubElement(sc, 'label2').text = 'Common Shortcut'
        ET.SubElement(sc, 'icon').text = 'special://skin/extras/icons/' + icon
        ET.SubElement(sc, 'thumb')
        ET.SubElement(sc, 'action').text = action
        props.append(['mainmenu', label_id if label_id != 'power' else '33060', 'icon',
                      'special://skin/extras/icons/' + icon])

    ET.indent(root, '\t')
    ET.ElementTree(root).write(os.path.join(out_dir, 'mainmenu.DATA.xml'), encoding='utf-8')
    with open(os.path.join(out_dir, 'skin.arctic.zephyr.mod.properties'), 'w', encoding='utf-8', newline='\n') as f:
        json.dump(props, f, indent=4, ensure_ascii=False)
    print('ok: %d voci di menu, %d proprieta' % (len(MENU) + len(FIXED), len(props)))


if __name__ == '__main__':
    here = os.path.dirname(os.path.abspath(__file__))
    build(sys.argv[1] if len(sys.argv) > 1 else
          os.path.join(here, '..', 'plugin.video.s4me.bridge', 'resources', 'setup'))
