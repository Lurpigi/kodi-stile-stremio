# Come funziona

## Perché serve un addon "ponte"

1. **Riprodurre da TMDb Helper.** TMDb Helper conosce il titolo per ID TMDB e lo passa a un *player* (un file JSON). Un player che naviga le cartelle di Stream4Me non funziona: nelle sue liste Stream4Me assegna l'indirizzo del poster al campo "percorso" di ogni elemento (`'poster_path': 'path'` in `platformcode/platformtools.py`, funzione `set_infolabels`), quindi la navigazione automatica finisce su un'immagine.
   Il ponte usa direttamente le funzioni di Stream4Me (ricerca dei siti, elenco episodi) e gli passa un elemento da riprodurre con la modalità `play_from_library`, la stessa della libreria di Kodi.
2. **Ricerca veloce e progressiva.** La ricerca globale di Stream4Me chiede a TMDB i dati di *ogni* risultato di *ogni* sito (oltre 700 richieste per "JoJo", 79 s) e mostra tutto solo alla fine, mescolando serie, OAV e film.
3. **Righe leggere.** Stream4Me chiede a TMDB sempre le immagini *original* (fino al 4K). Su una TV con 1 GB di RAM, decodificarne decine per la home **fa chiudere Kodi**.

## Il percorso di un "Riproduci"

```
TMDb Helper  ──  players/s4me.json
   plugin://plugin.video.s4me.bridge/?type=episode&tmdb=45790&season=6&episode=1&title=...
        │
        ▼
main.py  make_target()           fonti.Target.load(): 2–3 richieste TMDB
        │                         titoli it/en/originale/alternativi, nomi delle stagioni,
        │                         titolo dell'episodio
        ▼
finestra.choose_source()   ◄───  fonti.Search (thread, 8 siti in parallelo)
  finestra che si riempie         per ogni sito abilitato nella ricerca globale di S4Me:
  ogni 100 ms                       mainlist → azioni di ricerca → search(titolo)
        │                           Target.match(): il risultato è la serie/film giusto? quale stagione/parte?
        │                           serie → elenco episodi del sito → episodio giusto
        ▼
main.play_with_s4me()            elemento S4Me con action=play_from_library
  + tag_for_trakt()               serie, stagione, episodio, tmdb_id sull'elemento
        │
        ▼
Stream4Me: finestra dei server → video        Trakt: scrobbling (script.trakt.ids da TMDb Helper)
```

Due dettagli che contano:
- **TMDB spento solo nel ponte.** Durante la ricerca i siti non devono chiedere a TMDB i dati di ogni risultato. Stream4Me lo ottiene spegnendo per qualche secondo l'impostazione *tmdb_active*; il ponte invece fa rispondere `False` a `config.get_setting('tmdb_active')` solo nel proprio processo (`main.no_tmdb_lookups`), così le righe di Stream4Me caricate nel frattempo non perdono le locandine e il servizio di Stream4Me non scatta.
- **Chiusura.** Stream4Me apre un database (`core.db`) con un thread di scrittura per tabella, che resta in attesa finché la tabella non viene chiusa. Kodi considera finito un addon solo quando tutti i suoi thread sono finiti: senza `db.close()` il ponte restava in memoria fino all'uscita da Kodi, che doveva poi ucciderlo (uscita lenta e TV che sembrava bloccata alla riapertura). Ora `main.py` aspetta i siti ancora in corso (al massimo 30 s, dopo che il video è già partito) e chiude il database.

### Riconoscere i risultati (`fonti.Target.match`)

- I nomi validi sono titolo italiano, inglese, originale e alternativi TMDB, normalizzati (minuscole, senza accenti, punteggiatura e tag come `[ITA]`). I titoli alternativi che contengono il nome di una stagione non sono considerati nomi della serie.
- Un risultato è buono se **inizia** con uno dei nomi. Il resto del titolo dice quale stagione è:
  - nome della stagione TMDB (es. *Stone Ocean* → stagione 5, *Golden Wind* = *Vento Aureo* → 4);
  - `Parte 2`, `Part 2`, `Cour 2` → parte della stagione;
  - `Stagione 2`, `Season 2`, numero finale (*Stardust Crusaders 2*).
- Scarta OAV, OVA, film, speciali e serie omonime di anni diversi (remake, live action).
- Per i film: il resto del titolo deve essere vuoto e l'anno entro ±1.

### Trovare l'episodio (`Search._find_episode`)

Molti siti anime dividono una stagione TMDB in più "serie" (*Stone Ocean*, *Stone Ocean Parte 2*, *Parte 3*), numerate ciascuna da 1.
- Se il sito conosce le stagioni (es. *2x05*), serve la coppia esatta stagione/episodio.
- Altrimenti si scorrono le parti in ordine: l'episodio 15 di Stone Ocean (Parte 1 di 12 episodi) diventa *Parte 2 · Ep. 3*.
- Se una parte precedente non ha numeri affidabili o manca, non si indovina: la fonte diventa *"scegli l'episodio"*.
- Per le serie non divise si usa il numero assoluto (episodio 10 = *Ep. 10*).

### La finestra (`finestra.py`)

`WindowXMLDialog` con il layout `resources/skins/Default/1080i/s4me-ponte-fonti.xml`: titolo, stato, lista con logo del sito. Le fonti arrivano da una coda riempita dal thread di ricerca. Indietro imposta `cancel` e la ricerca si ferma.

## Righe di Stream4Me leggere (`mode=lista`)

`plugin://plugin.video.s4me.bridge/?mode=lista&item=<elemento S4Me>` esegue la stessa funzione del canale, sostituisce le immagini TMDB `original` con `w500` (poster) e `w1280` (sfondi) e fa disegnare la lista a Stream4Me. I link restano quelli di Stream4Me, quindi aprire un elemento è identico ad aprirlo da Stream4Me.

**Cache.** Preparare una di queste liste costa 7–10 s anche a TV libera (il sito, poi TMDB per ogni elemento), e all'avvio di Kodi la skin carica le righe di tutte le voci di menu insieme, tre alla volta. Il ponte salva l'ultima lista in `userdata/addon_data/plugin.video.s4me.bridge/liste/`: la riga si mostra subito dalla copia (1,5 s invece di 9,7 s per AnimeUnity) e, se la copia ha più di 20 minuti, viene ripreparata dopo essere stata mostrata, pronta per la volta successiva. Una copia più vecchia di 3 giorni non si usa.

Gli elementi usati sono in `tools/s4me_liste.json` (URL di una voce del menu del canale, ricavato con JSON-RPC `Files.GetDirectory` su `plugin://plugin.video.s4me/?channel=<canale>&action=mainlist`).

## La home

`tools/genera_home.py` genera i due file di Skin Shortcuts:
- `mainmenu.DATA.xml`: voci di menu;
- `skin.arctic.zephyr.mod.properties`: righe (widget) di ogni voce.

La skin mostra le righe dalla seconda in poi solo con `widgetEnable.N = yes`, che il generatore imposta. "Configura tutto" copia i file e cancella `skin.arctic.zephyr.mod.hash`, così la skin ricostruisce la home.

Opzioni della skin impostate da "Configura tutto" (`setup.py`):

| Opzione | Effetto |
|---|---|
| `home.vertical` | Menu verticale a sinistra |
| `home.modernwidgets`, `home.vertical.widgets` | Righe di copertine impilate |
| `disable.widgets.onback.go.back.to.position.0` | Indietro porta subito al menu |
| `enable.widgets.onup.go.back.to.last.widget` (spenta) | ↑ dalla prima riga non torna all'ultima |

Percorsi di TMDb Helper 6 usati nelle righe: `sync_ondeck` (Continua a guardare), `sync_nextepisodes`, `trakt_recommendations`, `trakt_trending`, `trakt_mostviewers`. I vecchi `trakt_watchlist` e `trakt_nextepisodes` non esistono più.

Anime e serie si dividono per paese d'origine: le righe di Serie TV hanno `exclude_key=country&exclude_value=Japan / JP`, quelle di Anime `filter_key=country&filter_value=Japan / JP` (in `tools/genera_home.py`). Il genere non basta, perché "Animation" comprende anche I Simpson o Arcane, e TMDb Helper accetta un solo filtro e una sola esclusione per lista. Il paese vale "Japan" in Continua a guardare e "JP" in altre liste, per questo si filtra su entrambi (valori separati da ` / `, confronto "contiene" senza maiuscole).

## Libreria (`libreria.py`)

- **Voce di menu.** I file della home contengono sempre la voce `libreria`. "Configura tutto" la toglie se l'impostazione `show_library` è spenta. Quando le impostazioni cambiano, il servizio (`onSettingsChanged`) mette o toglie la voce nel `mainmenu.DATA.xml` e nelle proprietà attuali (prima di Cerca), cancella l'hash di Skin Shortcuts e lancia `ReloadSkin()`: il resto del menu non viene toccato.
- **Righe.** `?mode=libreria&tipo=serie|film` chiama `list_tvshows` / `list_movies` della videoteca di Stream4Me (`specials/videolibrary.py`), toglie le voci di servizio (*Aggiorna videoteca*, *Configura*), riduce le immagini e lascia disegnare la lista a Stream4Me: apertura e menu contestuale sono quelli della videoteca. Niente cache: si legge dal disco.
- **Aggiornare le righe.** Kodi ricarica una riga solo quando cambia il suo indirizzo, e solo se è visibile. L'indirizzo contiene `&v=$INFO[Window(Home).Property(s4me_ponte.libreria.v)]`; ogni 10 s il servizio calcola un'impronta delle cartelle di serie e film della videoteca e, se è cambiata, aggiorna la proprietà. Una riga vuota sarebbe nascosta e non si ricaricherebbe più: per questo, senza titoli, la riga mostra una casella di aiuto.
- **Aggiungere.** Il menu contestuale (`contesto.py`, visibile solo con la Libreria attiva e su elementi di TMDb Helper) apre `?mode=aggiungi&type=movie|tv&tmdb=…`. La ricerca è quella della riproduzione con `whole_title=True`: per le serie si ferma al titolo, senza cercare l'episodio. Sull'elemento scelto il ponte imposta l'ID TMDB, completa i dati da TMDB e segna `tmdb_stat`, così Stream4Me non chiede di nuovo quale titolo sia; poi chiama `videolibrarytools.add_tvshow` / `add_movie` di Stream4Me, come fa la voce *Aggiungi alla videoteca*.

## Memoria (TV da 1 GB)

- Al massimo 5 righe per voce di menu; con 6 righe piene Android chiudeva Kodi.
- Righe di Stream4Me sempre tramite il ponte (immagini ridotte).
- TMDb Helper con qualità artwork *Media*.
- `advancedsettings.xml`: `imageres` 540 e `fanartres` 720 (cache immagini più piccola).
- **Non** usare come riga il menu "Novità" globale di Stream4Me: mostra una finestra di avanzamento a ogni caricamento e in modalità silenziosa va in errore (`specials/news.py`, funzione `novedades`).

## Siti e aggiornamenti

- `siti.py`: i siti della ricerca sono l'impostazione per canale `include_in_global_search` di Stream4Me. La prima esecuzione di Configura tutto la imposta su StreamingCommunity, AnimeUnity e AnimeSaturn (`DEFAULT_SITES`) (`default_sites_done`, impostazione nascosta del ponte, evita di riscriverla le volte successive).
- `service.py` + `aggiorna.py`: il servizio resta attivo (per la Libreria) e 90 s dopo l'avvio (per non rubare processore al caricamento delle righe), legge `releases/latest` dall'API di GitHub, scarica lo zip e il suo `.sha256`, verifica il checksum, controlla che lo zip contenga solo `plugin.video.s4me.bridge/…`, lo estrae accanto all'addon e scambia le cartelle (con ripristino in caso di errore), poi `UpdateLocalAddons`. Le funzioni di `aggiorna.py` senza "kodi" nel nome non usano Kodi e si provano sul PC.

## Compatibilità con gli aggiornamenti di Stream4Me

Il ponte usa poche funzioni di base di Stream4Me, presenti da anni (ereditate da Alfa):
- `core.item.Item`, `core.tmdb`;
- `specials.search.get_channels`;
- le funzioni `mainlist`, `search` ed elenco episodi dei canali;
- `platformcode.platformtools.channelImport` e `render_items`;
- l'azione `play_from_library`.

Se un aggiornamento le cambia, il ponte mostra *"Errore: vedi kodi.log"* o una riga vuota e va adattato. Stream4Me continua comunque a funzionare da solo. Anche gli elementi in `tools/s4me_liste.json` possono cambiare se un sito cambia menu.
