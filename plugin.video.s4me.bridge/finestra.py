# -*- coding: utf-8 -*-
"""Finestra di scelta della fonte che si riempie mentre la ricerca prosegue."""
import queue
import time

import xbmc
import xbmcaddon
import xbmcgui

ACTION_BACK = (9, 10, 92, 110)      # parent dir, previous menu, back, stop... chiudono


class FontiWindow(xbmcgui.WindowXMLDialog):
    def onInit(self):
        self.lst = self.getControl(10)
        self.getControl(1).setLabel(self.heading)
        self.ready = True

    def onClick(self, control_id):
        if control_id == 10:
            self.choice = self.lst.getSelectedPosition()
            self.close()

    def onAction(self, action):
        if action.getId() in ACTION_BACK:
            self.choice = None
            self.close()

    def close(self):
        self.closed = True
        xbmcgui.WindowXMLDialog.close(self)


def choose_source(search, heading, channel_info, manual_label):
    """Mostra le fonti appena arrivano. Ritorna la Source scelta, 'manual' o None."""
    incoming = queue.Queue()
    search.on_source = incoming.put
    win = FontiWindow('s4me-ponte-fonti.xml', xbmcaddon.Addon().getAddonInfo('path'), 'Default', '1080i')
    win.heading, win.ready, win.closed, win.choice = heading, False, False, None
    sources = []
    manual_added = False
    started = time.time()
    search.start()
    win.show()
    monitor = xbmc.Monitor()
    last_status = None
    elapsed = None                       # durata della ricerca, fissata quando finisce
    try:
        while not win.closed and not monitor.abortRequested():
            if win.ready:
                while True:
                    try:
                        src = incoming.get_nowait()
                    except queue.Empty:
                        break
                    name, thumb = channel_info(src.channel)
                    detail = ' · '.join(x for x in (src.lang, src.detail) if x)
                    li = xbmcgui.ListItem(name, detail)
                    li.setArt({'icon': thumb or '', 'thumb': thumb or ''})
                    position = len(sources)
                    sources.append(src)
                    win.lst.addItem(li)
                    if position == 0:
                        win.setFocusId(10)
                if search.finished and not manual_added and incoming.empty():
                    li = xbmcgui.ListItem(manual_label, 'Apre la ricerca di Stream4Me')
                    li.setArt({'icon': 'DefaultAddonsSearch.png', 'thumb': 'DefaultAddonsSearch.png'})
                    win.lst.addItem(li)
                    manual_added = True
                    if not sources:
                        win.setFocusId(10)
                total = len(search.channels)
                if search.finished:
                    if elapsed is None:
                        elapsed = time.time() - started
                    status = 'Ricerca completata in %d s · %d fonti' % (elapsed, len(sources))
                elif total:
                    status = 'Cerco su %d siti… %d completati · %d fonti' % (
                        total, search.done_channels, len(sources))
                else:
                    status = 'Preparo la ricerca…'
                if status != last_status:
                    win.getControl(2).setLabel(status)
                    last_status = status
            xbmc.sleep(100)
    finally:
        if not win.closed:
            win.close()
        choice = win.choice
        del win
        search.cancel.set()
    if choice is None:
        return None
    return sources[choice] if choice < len(sources) else 'manual'
