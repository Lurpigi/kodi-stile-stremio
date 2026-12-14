# -*- coding: utf-8 -*-
"""Siti di Stream4Me usati dalla ricerca del ponte.

E' la stessa impostazione di S4Me ("Canali inclusi nella ricerca", salvata per canale),
qui senza i passaggi intermedi e senza i siti torrent. Richiede comune.load_s4me().
"""
import xbmcaddon
import xbmcgui

# Film e serie: solo StreamingCommunity. CB01 trova gli stessi titoli, ma a dicembre 2026 i suoi link
# Mixdrop erano rimossi per 3 episodi su 3 e 1 film su 3; HD4ME non ha i film recenti.
# Anime: AnimeUnity e AnimeSaturn (divide le stagioni in modo diverso, trova episodi che AnimeUnity non ha).
DEFAULT_SITES = ('streamingcommunity', 'animeunity', 'animesaturn')
DEFAULT_NAMES = 'StreamingCommunity, AnimeUnity e AnimeSaturn'
_DONE = 'default_sites_done'      # impostazione nascosta: predefiniti gia' applicati una volta


def searchable_channels():
    """[(id, nome, categorie, logo)] dei siti che possono stare nella ricerca, torrent esclusi."""
    from platformcode import config
    from core import channeltools   # prima di channelselector: al contrario l'import di S4Me e' circolare
    import channelselector
    result = []
    for ch in channelselector.filterchannels('all'):
        params = channeltools.get_channel_parameters(ch.channel) if ch.action else {}
        categories = params.get('categories') or []
        if params.get('include_in_global_search') and 'torrent' not in categories:
            names = ', '.join(config.get_localized_category(c) for c in categories)
            result.append((ch.channel, ch.title, names, ch.thumbnail or ''))
    return result


def enabled(channel):
    from platformcode import config
    return bool(config.get_setting('include_in_global_search', channel))


def save(chosen):
    from platformcode import config
    for channel, _, _, _ in searchable_channels():
        config.set_setting('include_in_global_search', channel in chosen, channel)


def choose(log, notify):
    channels = searchable_channels()
    items = []
    for _, title, categories, thumb in channels:
        li = xbmcgui.ListItem(title, categories)
        li.setArt({'icon': thumb, 'thumb': thumb})
        items.append(li)
    current = [i for i, (channel, _, _, _) in enumerate(channels) if enabled(channel)]
    picked = xbmcgui.Dialog().multiselect('Siti in cui cercare', items, preselect=current, useDetails=True)
    if picked is None:
        return
    chosen = [channels[i][0] for i in picked]
    save(chosen)
    log('search sites: %s' % chosen)
    notify('Ricerca su %d siti' % len(chosen))


def apply_defaults(log, only_first_time=True):
    """Imposta i siti predefiniti. Con only_first_time non tocca una scelta gia' fatta."""
    addon = xbmcaddon.Addon()
    if only_first_time and addon.getSettingBool(_DONE):
        return False
    save(DEFAULT_SITES)
    addon.setSettingBool(_DONE, True)
    log('default search sites: %s' % (DEFAULT_SITES,))
    return True
