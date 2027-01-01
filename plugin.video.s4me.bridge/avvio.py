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
import prossimo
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

def follow(target, sites=None):
    """Segue il video fino alla fine e, se l'utente lo chiede, passa agli episodi dopo.

    Ritorna i numeri [stagione, episodio] degli episodi seguiti, l'ultimo per ultimo, o None se
    nel frattempo e' partito un altro video o si e' andati a cercare a mano.
    """
    followed = [[target.season, target.episode]]
    offer = True
    while True:
        outcome = watch(target, offer)
        if outcome in ('ended', 'other'):
            return followed if outcome == 'ended' else None
        following, queue = outcome
        back = queue.pressed() == prossimo.PREVIOUS
        curtain = prossimo.Curtain(heading(following), 'Episodio precedente' if back else 'Prossimo episodio')
        stopped = None

        def change():
            curtain.open()
            stop_video(stopped)

        try:
            if queue.pressed():             # dal menu del video
                curtain.open()
                queue.answer()              # con "successivo" Kodi lo ferma da solo
                if back:
                    xbmc.Player().stop()
                wait_stopped()
                stopped = time.time()
            answer = choose_and_play(following, sites=sites, before=change)
        finally:
            curtain.close()
            queue.answer()
        if answer == 'manual':
            import principale
            stop_video()
            principale.open_manual_search('tv', target.query)
            return None
        if answer:
            target, offer = following, True
            if back:
                followed.pop()              # lasciato a meta': non e' visto
            followed.append([target.season, target.episode])
        elif not xbmc.Player().isPlayingVideo():
            return followed
        else:
            offer = False               # scelta chiusa: si resta sul video di prima


def wait_stopped():
    player, monitor = xbmc.Player(), xbmc.Monitor()
    for _ in range(50):
        if not player.isPlaying() or monitor.waitForAbort(0.1):
            break


def stop_video(stopped=None):
    """Ferma l'episodio in corso e da' il tempo a Stream4Me e a Trakt di accorgersene: senza,
    prenderebbero il video nuovo per quello di prima. stopped: quando si e' gia' fermato."""
    if xbmc.Player().isPlaying():
        xbmc.Player().stop()
        wait_stopped()
        stopped = time.time()
    if stopped:
        xbmc.Monitor().waitForAbort(max(0.01, 1.5 - (time.time() - stopped)))


def watch(target, offer=True):
    """Aspetta la fine del video. Se l'episodio e' stato visto, ricorda il successivo.

    'ended', 'other' se nel frattempo e' partito un altro video, o (titolo da aprire, coda) se si
    e' chiesto un altro episodio, dal pulsante o dal menu (il video e' ancora in corso).
    """
    if target.kind != 'tv' or not riproduci.wait_playing(30):
        return 'ended'
    player, monitor = xbmc.Player(), xbmc.Monitor()
    position = total = 0
    mine = None
    button = prossimo.Offer(target, next_episode(target), previous_episode(target)) if offer else None
    try:
        while player.isPlayingVideo() and not monitor.waitForAbort(0.2 if button and button.busy() else 1):
            try:
                playing = player.getPlayingFile()
                mine = mine or playing
                if playing != mine:
                    return 'other'
                position, total = player.getTime(), player.getTotalTime()
            except RuntimeError:
                break
            if button and button.update(position, total):
                return button.wanted(), button.queue
    finally:
        if button:
            button.finish()
    if button and button.queue.pressed():       # si e' fermato prima che ce ne accorgessimo
        return button.wanted(), button.queue
    if total and position / total >= WATCHED:
        target.memory.remember(last=next_episode(target))
        target.memory.save()
        log('episode finished: next is %s' % target.memory.last)
    return 'ended'


def next_episode(target):
    count = (target.seasons.get(target.season) or {}).get('count') or 0
    if target.episode >= count and (target.season + 1) in target.seasons:
        return [target.season + 1, 1]
    return [target.season, target.episode + 1]


def previous_episode(target):
    """[stagione, episodio] prima di questo, o None."""
    if target.episode > 1:
        return [target.season, target.episode - 1]
    count = (target.seasons.get(target.season - 1) or {}).get('count') or 0
    return [target.season - 1, count] if target.season > 1 and count else None
