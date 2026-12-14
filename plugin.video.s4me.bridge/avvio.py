# -*- coding: utf-8 -*-
"""Dal titolo al video: finestra delle fonti, scelta, riproduzione, memoria dell'episodio.

Usato da principale.py (film ed episodi) e da serie.py (scheda della serie).
"""
import threading
import time

import xbmc
import xbmcgui

import comune
import cronologia
import finestra
import fonti
import riproduci
import veloce
from comune import log, log_error, notify

WATCHED = 0.85           # oltre questa parte di video l'episodio e' visto: si passa al successivo


class Cancelled(Exception):
    """L'utente ha chiuso una delle domande."""


def load(target=None):
    """Carica Stream4Me e, nello stesso tempo, i dati del titolo. Ritorna la funzione che
    riaccende le richieste a TMDB di Stream4Me."""
    started = time.time()
    names = None
    if target is not None:
        names = threading.Thread(target=target.load)
        names.start()
    comune.load_s4me()
    veloce.install()
    restore = veloce.no_tmdb_lookups()
    if names:
        names.join()
    log('ready in %.1fs' % (time.time() - started))
    return restore


def heading(target):
    if target.kind == 'movie':
        return '%s%s' % (target.title, ' (%s)' % target.year if target.year else '')
    head = '%s · S%02dE%02d' % (target.title, target.season or 0, target.episode or 0)
    if target.episode_title:
        head += ' · ' + target.episode_title
    return head


# ---------------------------------------------------------------- domande

def choose(items, title, entry, preselect=-1):
    """Una sola voce: la prende. Piu' voci: elenco con icone. Cancelled se si chiude."""
    if len(items) == 1:
        return items[0]
    listitems = []
    for it in items:
        label, thumb = entry(it)
        li = xbmcgui.ListItem(label)
        li.setArt({'icon': thumb or '', 'thumb': thumb or ''})
        listitems.append(li)
    position = xbmcgui.Dialog().select(title, listitems, useDetails=True, preselect=preselect)
    if position < 0:
        raise Cancelled()
    return items[position]


def pick_by_hand(source, target):
    """La fonte non ha l'episodio pronto: elenco episodi del sito, con quello cercato preselezionato."""
    from platformcode import platformtools
    module = platformtools.channelImport(source.channel)
    episodes = fonti.list_episodes(module, source.item, target.season)
    if not episodes:
        raise riproduci.NotPlayable('Nessun episodio trovato su questo sito')
    guess = next((i for i, it in enumerate(episodes) if fonti.ep_number(it) == target.episode), -1)
    title = ('S%02dE%02d: scegli l\'episodio' % (target.season or 0, target.episode or 0)
             if target.kind == 'tv' else 'Scegli il video')
    return choose(episodes, title, lambda it: (fonti.clean_title(it), it.thumbnail or it.contentThumbnail), guess)


# ---------------------------------------------------------------- scelta e riproduzione

def choose_and_play(target, handle=-1, sites=None, always_ask=False, before=None):
    """Apre la finestra delle fonti e avvia quella scelta (before: vedi riproduci.play).

    True se il video e' partito, 'manual' se si vuole cercare a mano, altrimenti False.
    """
    memory = target.memory

    def remembered_server(channel):
        choice = memory.choice
        return choice[2] if choice and choice[0] == channel else None

    def prepare(source):
        item = pick_by_hand(source, target) if source.needs_choice else source.item
        return riproduci.prepare(item, target, remembered_server(source.channel))

    def choose_server(ready):
        item = choose(ready.servers, 'Scegli il server', lambda s: (
            '%s %s' % (riproduci.server_name(s), '[%s]' % s.quality if s.quality else ''), s.thumbnail))
        return riproduci.prepare_server(ready, ready.servers.index(item))

    # con sites (scheda della serie) i dati del titolo ci sono gia'
    def prepare_search():
        load(None if sites else target)

    search = fonti.Search(target, None, sites=sites, prepare=prepare_search)
    picker = finestra.Picker(search, lambda: heading(target), 'Cerca a mano in Stream4Me',
                             prepare=prepare, choose_server=choose_server,
                             auto=not always_ask and comune.setting('auto_play'),
                             auto_single=not always_ask and comune.setting('auto_single'))
    started = False
    try:
        with comune.busy():
            choice = picker.run()
        if choice is None or choice == 'manual':
            riproduci.refuse(handle)
            return choice or False
        source, ready = choice
        with comune.busy():
            started = start(source, ready, target, handle, before)
        if started and target.kind == 'tv':
            server = getattr(ready.item, 'bridge_server', '') if ready.item else ''
            memory.remember(choice=[source.channel, source.lang, server or ''],
                            last=[target.season, target.episode])
        return started
    finally:
        # il video e' gia' partito: qui si aspettano solo i siti ancora in corso
        search.cancel.set()
        if not search.wait(30):
            log('search still running after 30 s')
        memory.save()
        if target.kind == 'movie':              # le serie le ricorda la scheda (serie.py)
            cronologia.add('movie', target.tmdb_id, target.title, target.year, target.poster)


def start(source, ready, target, handle, before=None):
    if ready.item is not None:
        try:
            if riproduci.play(ready, handle, before):
                return True
            riproduci.refuse(handle)
            return False
        except Exception:
            log_error('play inside the bridge failed')
    if before:
        before()
    riproduci.hand_over(ready.parent or source.item, target, handle)
    return True


def open_item(url, handle):
    """Elemento di una riga di Stream4Me: si apre senza cercarlo."""
    load()
    from core.item import Item
    item = Item().fromurl(url)
    progress = xbmcgui.DialogProgress()
    progress.create(comune.HEADING, 'Apro %s…' % fonti.clean_title(item))
    ready = None
    try:
        ready = riproduci.prepare(item, None)
        if ready.servers:
            ready = riproduci.prepare_server(ready, 0)
        title = fonti.clean_title(item)         # senza i colori del testo di Stream4Me
        ready.item.title = ready.item.infoLabels['title'] = title
    except riproduci.NotPlayable as e:
        notify(str(e))
    except Exception:
        log_error('open failed')
        notify('Il video non si apre')
    finally:
        cancelled = progress.iscanceled()
        progress.close()
    if ready is None or cancelled or not riproduci.play(ready, handle):
        riproduci.refuse(handle)


# ---------------------------------------------------------------- dopo l'avvio

def follow(target):
    """Aspetta la fine del video. Se l'episodio e' stato visto, ricorda il successivo.

    Ritorna False se nel frattempo e' partito un altro video.
    """
    if target.kind != 'tv' or not riproduci.wait_playing(30):
        return True
    player, monitor = xbmc.Player(), xbmc.Monitor()
    position = total = 0
    mine = None
    while player.isPlayingVideo() and not monitor.waitForAbort(2):
        try:
            playing = player.getPlayingFile()
            mine = mine or playing
            if playing != mine:
                return False
            position, total = player.getTime(), player.getTotalTime()
        except RuntimeError:
            break
    if total and position / total >= WATCHED:
        target.memory.remember(last=next_episode(target))
        target.memory.save()
        log('episode finished: next is %s' % target.memory.last)
    return True


def next_episode(target):
    count = (target.seasons.get(target.season) or {}).get('count') or 0
    if target.episode >= count and (target.season + 1) in target.seasons:
        return [target.season + 1, 1]
    return [target.season, target.episode + 1]
