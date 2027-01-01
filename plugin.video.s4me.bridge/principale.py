# -*- coding: utf-8 -*-
"""S4Me Ponte: collega TMDb Helper (o qualsiasi catalogo con ID TMDB) a Stream4Me.

URL accettati (plugin://plugin.video.s4me.bridge/?...):
  type=movie&tmdb=<id>[&title=..&year=..]
  type=episode&tmdb=<id serie>&season=<n>&episode=<n>[&title=..&year=..]
      &scegli=1  mostra sempre le fonti, senza avvio automatico
      &debug=1   ricerca senza finestra, risultati in kodi.log
  mode=serie&tmdb=<id>[&title=..&season=..&episode=..]   scheda della serie (serie.py)
  mode=riga&id=<riga>           riga della home non ancora pronta (righe.py); le altre le disegna main.py
  mode=righe_aggiorna           rifa' le righe scadute (chiamata dal servizio)
  mode=apri&item=<elemento>     apre un elemento di Stream4Me gia' pronto, senza cercarlo
  mode=cerca                    pagina di ricerca, con i titoli aperti di recente (cerca.py)
  mode=lista&item=<elemento>    lista di Stream4Me come riga (home create prima della 0.7)
  mode=prossimo                 tasto "successivo" durante un video (main.py)
  mode=setup                    "Configura tutto" (setup.py)
  mode=trakt                    collega Trakt
  mode=siti, mode=siti_predefiniti   siti usati dalla ricerca (siti.py)
  mode=aggiorna                 controlla gli aggiornamenti (aggiorna.py)
  mode=impostazioni
  mode=libreria&tipo=serie|film  righe della Libreria (libreria.py)
  mode=libreria_aiuto           come si aggiungono titoli alla Libreria
  mode=aggiungi&type=movie|tv&tmdb=<id>[&title=..&year=..]   aggiunge alla videoteca di Stream4Me
  (niente)                      menu dell'addon

Flusso di film ed episodi:
  1. si apre la finestra delle fonti (finestra.py) e intanto si caricano Stream4Me e i dati
     del titolo, dalla memoria (memoria.py) o da TMDB;
  2. si cerca su tutti i siti abilitati in Stream4Me, in parallelo (fonti.py); ogni fonte
     compare subito e la prima si prepara gia';
  3. la fonte scelta, o quella usata l'ultima volta per la serie, si apre qui dentro con le
     funzioni di Stream4Me (riproduci.py). Stream4Me non viene modificato.
"""
import sys
from urllib.parse import parse_qsl, quote_plus

import xbmc
import xbmcaddon
import xbmcgui
import xbmcplugin

import comune
from comune import BRIDGE, S4ME, log, log_error, notify

HANDLE = int(sys.argv[1]) if len(sys.argv) > 1 and sys.argv[1].lstrip('-').isdigit() else -1
PARAMS = dict(parse_qsl(sys.argv[2][1:])) if len(sys.argv) > 2 else {}


def open_manual_search(kind, title):
    """Ripiego: apre la normale ricerca di S4Me per scegliere a mano."""
    url = S4ME + '?channel=search&action=new_search&mode=%s&search_text=%s' % (
        'movie' if kind == 'movie' else 'tvshow', quote_plus(title))
    xbmc.executebuiltin('ActivateWindow(Videos,"%s",return)' % url)


# ---------------------------------------------------------------- film ed episodi

def make_target():
    import fonti
    kind = 'movie' if PARAMS['type'] == 'movie' else 'tv'
    return fonti.Target(kind, PARAMS['tmdb'], fonti.to_int(PARAMS.get('season')),
                        fonti.to_int(PARAMS.get('episode')), PARAMS.get('title', ''), PARAMS.get('year'))


def run_debug(target):
    """Ricerca senza finestra: scrive in kodi.log i tempi e le fonti trovate."""
    import time
    import avvio
    import fonti
    started = time.time()
    search = fonti.Search(target, lambda src: log('DEBUG +%.1fs %s | %s | %s | %s' % (
        time.time() - started, src.channel, src.lang, src.detail, fonti.clean_title(src.item))),
        prepare=lambda: avvio.load(target))
    search.start()
    while not search.finished and time.time() - started < 240:
        xbmc.sleep(100)
    log('DEBUG finished=%s after %.1fs, %d sources' % (search.finished, time.time() - started, search.found))
    if HANDLE >= 0:
        xbmcplugin.endOfDirectory(HANDLE, succeeded=True)


def play():
    import avvio
    target = make_target()
    if PARAMS.get('debug'):
        return run_debug(target)
    outcome = avvio.choose_and_play(target, HANDLE, always_ask=bool(PARAMS.get('scegli')))
    if outcome == 'manual':
        open_manual_search(target.kind, target.query)
    elif outcome:
        avvio.follow(target)


def open_item():
    """Un elemento di Stream4Me gia' pronto (righe dei siti): niente ricerca, si apre e basta."""
    import avvio
    avvio.open_item(PARAMS['item'], HANDLE)


def add_to_library():
    """Aggiunge un film o una serie alla videoteca di Stream4Me (menu contestuale, contesto.py).

    Cerca il titolo sui siti come per la riproduzione, ma si ferma al titolo intero: si
    sceglie il sito (per gli anime anche la stagione o la parte, che sui siti sono titoli
    separati) e il salvataggio lo fa Stream4Me, come dal suo menu "Aggiungi alla videoteca".
    """
    import avvio
    import finestra
    import fonti
    target = make_target()
    restore = []
    search = fonti.Search(target, None, whole_title=True, prepare=lambda: restore.append(avvio.load(target)))
    picker = finestra.Picker(
        search, lambda: 'Aggiungi alla libreria: ' + (avvio.heading(target) if target.kind == 'movie' else target.title),
        'Cerca a mano in Stream4Me')
    try:
        choice = picker.run()
    finally:
        search.cancel.set()
        search.wait(30)
    if choice is None:
        return
    if choice == 'manual':
        open_manual_search(target.kind, target.query)
        return
    restore[0]()                        # da qui Stream4Me lavora come sempre, TMDB compreso
    from core import tmdb, videolibrarytools
    from platformcode import platformtools
    item = choice[0].item
    # Il titolo e' gia' noto (ID TMDB): Stream4Me non deve chiederlo con le sue finestre.
    item.infoLabels['tmdb_id'] = target.tmdb_id
    if target.kind == 'movie':
        item.contentType = 'movie'
        item.contentTitle = item.contentTitle or target.title
    else:
        item.contentType = 'tvshow'
        item.contentSerieName = item.contentSerieName or target.title
    season = item.infoLabels.pop('season', None)   # con la stagione TMDB darebbe i dati della stagione
    tmdb.set_infoLabels_item(item)
    if season:
        item.infoLabels['season'] = season
    item.tmdb_stat = True
    log('adding to library: %s %s tmdb=%s action=%s' % (item.channel, item.contentType, target.tmdb_id, item.action))
    if target.kind == 'movie':
        videolibrarytools.add_movie(item)
    else:
        videolibrarytools.add_tvshow(item, platformtools.channelImport(item.channel))
    import libreria
    libreria.watch()                    # la riga della Libreria si ricarica subito


# ---------------------------------------------------------------- menu e smistamento

def root_menu():
    """Menu mostrato aprendo l'addon dalla lista dei programmi/video."""
    icon = comune.addon_path('icon.png')
    entries = [
        ('Cerca', 'Cerca un film o una serie', BRIDGE + '?mode=cerca'),
        ('Configura tutto', 'Prima installazione: dipendenze, player, home e skin', BRIDGE + '?mode=setup'),
        ('Collega Trakt', 'Autorizza TMDb Helper e lo scrobbling di Trakt', BRIDGE + '?mode=trakt'),
        ('Siti in cui cercare', 'Meno siti, ricerca piu\' veloce: lascia solo quelli che usi', BRIDGE + '?mode=siti'),
        ('Impostazioni del ponte', 'Avvio automatico, siti preferiti, aggiornamenti', BRIDGE + '?mode=impostazioni'),
        ('Apri Stream4Me', 'Il menu originale di Stream4Me', S4ME),
    ]
    for label, plot, url in entries:
        li = xbmcgui.ListItem(label)
        li.setArt({'icon': icon, 'thumb': icon})
        li.getVideoInfoTag().setPlot(plot)
        is_folder = url == S4ME
        if not is_folder:                      # azione: Kodi esegue l'addon, non apre una cartella
            li.setProperty('IsPlayable', 'false')
        xbmcplugin.addDirectoryItem(HANDLE, url, li, isFolder=is_folder)
    xbmcplugin.addSortMethod(HANDLE, xbmcplugin.SORT_METHOD_NONE)
    xbmcplugin.endOfDirectory(HANDLE)


def directory(function, *args):
    """Esegue una funzione che disegna una lista; in caso di errore la lista si chiude vuota."""
    try:
        function(*args)
    except Exception:
        log_error('list failed')
        xbmcplugin.endOfDirectory(HANDLE, succeeded=False)


def main():
    mode = PARAMS.get('mode')
    if mode == 'riga' and PARAMS.get('id'):
        import righe
        directory(righe.show, PARAMS['id'], HANDLE)
    elif mode == 'lista' and PARAMS.get('item'):
        import righe
        directory(righe.show_old, PARAMS['item'], HANDLE)
    elif mode == 'righe_aggiorna':
        import righe
        righe.refresh_expired()
    elif mode == 'serie' and PARAMS.get('tmdb'):
        import serie
        title = serie.run(PARAMS)
        if title:
            open_manual_search('tv', title)
    elif mode == 'apri' and PARAMS.get('item'):
        open_item()
    elif mode == 'cerca':
        import cerca
        cerca.run()
    elif mode == 'setup':
        import setup
        comune.load_s4me()
        setup.run()
    elif mode == 'trakt':
        import setup
        setup.authorize_trakt()
    elif mode in ('siti', 'siti_predefiniti'):
        import siti
        comune.load_s4me()
        if mode == 'siti':
            siti.choose(log, notify)
        else:
            siti.apply_defaults(log, only_first_time=False)
            notify('Ricerca su ' + siti.DEFAULT_NAMES)
    elif mode == 'aggiorna':
        import aggiorna
        aggiorna.run_kodi(interactive=True)
    elif mode == 'impostazioni':
        xbmcaddon.Addon().openSettings()
    elif not PARAMS:
        root_menu()
    elif mode == 'libreria' and PARAMS.get('tipo') in ('serie', 'film'):
        import libreria
        directory(libreria.render, PARAMS['tipo'], HANDLE)
    elif mode == 'libreria_aiuto':
        import libreria
        libreria.show_help()
    elif mode == 'aggiungi' and PARAMS.get('type') in ('movie', 'tv') and PARAMS.get('tmdb'):
        add_to_library()
    elif PARAMS.get('type') in ('movie', 'episode') and PARAMS.get('tmdb'):
        play()
    else:
        if HANDLE >= 0:
            xbmcplugin.setResolvedUrl(HANDLE, False, xbmcgui.ListItem())
        notify('Apri un titolo da TMDb Helper e premi Riproduci')


def run():
    try:
        main()
    except Exception:
        log_error('error')
        if HANDLE >= 0 and (PARAMS.get('type') or PARAMS.get('mode') == 'apri'):
            xbmcplugin.setResolvedUrl(HANDLE, False, xbmcgui.ListItem())
        notify('Errore: vedi kodi.log')
    finally:
        comune.close_s4me()
        comune.release_windows()
