# Come funziona

## Perché serve un addon "ponte"

1. **Riprodurre da TMDb Helper.** TMDb Helper conosce il titolo per ID TMDB e lo passa a un *player* (un file JSON). Un player che naviga le cartelle di Stream4Me non funziona: nelle sue liste Stream4Me assegna l'indirizzo del poster al campo "percorso" di ogni elemento (`'poster_path': 'path'` in `platformcode/platformtools.py`, funzione `set_infolabels`), quindi la navigazione automatica finisce su un'immagine.
   Il ponte usa direttamente le funzioni di Stream4Me: ricerca dei siti, elenco episodi, server, riproduzione.
2. **Ricerca veloce e progressiva.** La ricerca globale di Stream4Me chiede a TMDB i dati di *ogni* risultato di *ogni* sito (oltre 700 richieste per "JoJo", 79 s) e mostra tutto solo alla fine, mescolando serie, OAV e film.
3. **Meno attese.** Passare da TMDb Helper a Stream4Me vuol dire avviare un processo Python dopo l'altro, e su una TV lenta ognuno costa 3–8 s. Il ponte fa tutto in uno solo, e ricorda quello che ha già trovato.
4. **Righe leggere.** Stream4Me chiede a TMDB sempre le immagini *original* (fino al 4K). Su una TV con 1 GB di RAM, decodificarne decine per la home **fa chiudere Kodi**.

## Dal clic al video

```
riga della home (mode=riga)          scheda della serie (mode=serie, serie.py)
   film, episodio                       stagioni ed episodi; intanto fonti.Sites cerca la serie
        │                                    │
        └──────────────┬─────────────────────┘      (anche dal player di TMDb Helper, s4me.json)
                       ▼
avvio.choose_and_play(target)
        │  memoria.py: nomi, risultati dei siti, episodi già trovati, ultima fonte
        ▼
finestra.Picker  ◄── fonti.Search (thread, un sito per thread)
  si riempie man mano      mainlist → azioni di ricerca → search(titolo)
  prepara la prima fonte   Target.match(): è la serie giusta? quale stagione o parte?
  mentre si sceglie        elenco episodi (solo la stagione che serve) → episodio
        ▼
riproduci.prepare()     server e indirizzo del video, con le funzioni di Stream4Me
riproduci.play()        platformtools.play_video di Stream4Me, con l'ultimo passo sostituito
        ▼
Kodi: video     Trakt: scrobbling (titolo, stagione ed episodio scritti da riproduci.describe)
```

- **Riproduzione (`riproduci.py`).** Fino alla 0.6 il ponte passava l'elemento a Stream4Me, che si riavviava in un altro processo, riproduceva un video finto per chiudere la richiesta e poi quello vero: 6–8 s. Ora chiama le stesse funzioni nel proprio processo e sostituisce solo `set_player` (la consegna a Kodi) e la domanda sulla qualità quando ce n'è una sola. Se questa strada va in errore, `hand_over()` usa quella di prima (`play_from_library`).
- **Qualità (`qualita.py`).** I flussi con più risoluzioni li apre `inputstream.adaptive`, che di suo sceglie in base alla banda misurata e alla risoluzione dello schermo. Con una qualità fissa il ponte aggiunge all'elemento `stream_selection_type=fixed-res` e `chooser_resolution_max`; con *Chiedi ogni volta* `ask-quality`. Se invece il server dà un indirizzo per risoluzione, sceglie il più alto entro il limite. Provato su Cowboy Bebop (AnimeUnity) su una TV 720p: Automatica 720p, Full HD 1080p (4,5 Mbit/s), Bassa 480p.
- **Episodio successivo e precedente (`prossimo.py`, `avvio.follow`).** Il processo che ha avviato il video lo segue fino alla fine e ascolta tre comandi:
  - **⏭ del menu**: chiede a Kodi l'elemento dopo della coda. Il ponte ci mette `?mode=prossimo`, che avvisa chi segue il video e risponde "niente" (`main.next_episode`); Kodi allora ferma il video. Negli ultimi 4 secondi l'elemento si toglie, altrimenti Kodi lo aprirebbe da solo a fine video. Per questo i video partono dalla coda e non da soli (`riproduci.deliver`).
  - **⏮ del menu**: dopo i primi 3 secondi Kodi lo passa al lettore, che negli streaming HLS (un solo "capitolo") lo ignora. `tasto.py` cambia quindi la sua riga in `1080i/Includes_OSD.xml` della skin: durante un episodio del ponte che ne ha uno prima scrive una proprietà della home, altrimenti resta `PlayerControl(Previous)`. Il servizio ricontrolla a ogni avvio, perché un aggiornamento della skin rimette l'originale.
  - **il pulsante verso la fine**, una finestra sopra il video. Qui il video continua finché la fonte nuova non è pronta.

  Tra un video e l'altro passano almeno 1,5 s: Stream4Me e Trakt devono accorgersi della fine, altrimenti scambiano il video nuovo per quello di prima. Una schermata nera con il titolo copre la home.
- **Memoria (`memoria.py`).** Un file per titolo in `addon_data/plugin.video.s4me.bridge/memoria/`: nomi e stagioni TMDB (3 giorni), risultati dei siti ed episodi trovati (14 giorni), ultima fonte e ultimo episodio. Dall'elenco di un sito si ricordano anche i 4 episodi successivi. Se un indirizzo ricordato non funziona più, si cancella e si cerca di nuovo.
- **Richieste in meno (`veloce.py`).** Modifiche valide solo nel processo del ponte: di StreamingCommunity si scarica solo la stagione cercata, la stessa pagina non si scarica due volte, e nessun sito chiede a TMDB i dati di ogni risultato (`config.get_setting('tmdb_active')` risponde `False`, senza toccare l'impostazione vera).
- **"Riprendi da…".** La domanda la fa Kodi, se ha un segnalibro per quell'indirizzo, altrimenti Stream4Me con il minuto salvato nel suo database: mai entrambi (`kodi_asked_resume`).
- **Chiusura (`comune.close_s4me`).** Stream4Me apre un database (`core.db`) con un thread di scrittura per tabella, che resta in attesa finché la tabella non viene chiusa; Kodi considera finito un addon solo quando tutti i suoi thread sono finiti. Chiudere è obbligatorio, ma non mentre un altro thread lo usa: a fine video Stream4Me scrive il minuto raggiunto, e una chiusura in quel momento blocca il thread per sempre, e con lui l'uscita da Kodi. Per questo nel processo del ponte `db.close()` non fa nulla, e il database si chiude una volta sola, quando gli altri thread hanno finito.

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

`WindowXMLDialog` con il layout `resources/skins/Default/1080i/s4me-ponte-fonti.xml`: titolo, stato, lista con logo del sito. Si apre prima ancora di caricare Stream4Me; le fonti arrivano da una coda riempita dal thread di ricerca. Indietro imposta `cancel` e la ricerca si ferma.

### La scheda della serie (`serie.py`)

Una richiesta a TMDB porta la serie e la stagione da mostrare; le altre stagioni si chiedono quando ci si ferma sopra. I dati restano validi 24 ore. I visti arrivano da TMDb Helper, che li tiene allineati a Trakt: prima si mostrano quelli ricordati. Il layout è `s4me-ponte-serie.xml`.

### Cerca (`cerca.py`)

Una finestra (`s4me-ponte-cerca.xml`) con tastiera e griglia. Un thread cerca 0,35 s dopo l'ultima lettera e scarta le risposte arrivate tardi. Usa `search/movie` e `search/tv` di TMDB, non `search/multi`, che non trova le parole scritte a metà; l'ordine lo decide `rank()`, per voti, popolarità e titoli che cominciano con il testo. I titoli aperti stanno in `cronologia.json` (`cronologia.py`).

### Chiudere una finestra (`comune.close_window`)

Il servizio di TMDb Helper legge cinque volte al secondo le proprietà della finestra aperta. Se in quell'istante la finestra viene distrutta, Kodi si arresta (`pthread_mutex_lock called on a destroyed mutex` in `CGUIWindow::GetProperty`). Per questo il ponte le chiude con `close_window()` e il processo le tiene in vita ancora 4 s, fino a `release_windows()`. Ogni finestra nuova deve fare lo stesso. Prova: 60 finestre chiuse durante 13.000 letture senza problemi; con la chiusura di prima Kodi si arrestava in circa un secondo.

## Le righe della home (`righe.py`)

`?mode=riga&id=<riga>` mostra una riga dalla copia in `addon_data/plugin.video.s4me.bridge/righe/`. Le righe sono elencate in `ROWS`: liste di TMDb Helper (lette con JSON-RPC) o funzioni di un canale di Stream4Me.

- **Perché una copia.** All'avvio la skin carica le righe di tutte le voci di menu insieme, tre alla volta, e le ricarica a ogni ritorno alla home: prepararle costava fino a 20 s l'una.
- **Disegno veloce (`main.py`, `disegna.py`).** Tutti gli addon Python di Kodi si dividono un solo processore logico, e all'avvio una quindicina di righe compete con i servizi. `main.py` è minuscolo: per una riga già pronta carica solo `disegna.py`, che legge la copia (`.dat`, formato `marshal`) senza importare altro; per tutto il resto passa a `principale.py`. Anche il servizio carica i suoi moduli solo dopo 15 s.
- **Aggiornamento.** Una copia vecchia (20 minuti per le righe di Trakt, 3 ore per le altre) si mostra lo stesso e si segna come scaduta. Il servizio la fa rifare a un processo a parte (`mode=righe_aggiorna`), una riga alla volta e mai mentre si guarda o si apre un video. Kodi ricarica una riga solo se cambia il suo indirizzo, che contiene `&v=$INFO[Window(Home).Property(s4me_ponte.riga.<id>)]`: se il contenuto è cambiato, si cambia la proprietà. Una riga che era vuota è nascosta e non si ricaricherebbe: in quel caso serve `ReloadSkin()`.
- **Dopo un video (`righe.after_video`).** TMDb Helper chiede a Trakt se c'è qualcosa di nuovo al massimo ogni 10 minuti e tiene la risposta nella proprietà `TMDbHelper.TraktNewSyncLastActivities.trakt` della home. La svuota solo per i video avviati da lui, quindi 20 s dopo ogni video lo fa il ponte, prima di rifare le righe personali.
- **Apertura.** Film ed episodi puntano al ponte, le serie alla scheda. Non sono segnati come riproducibili (`IsPlayable`): altrimenti chiudere la finestra delle fonti farebbe comparire *Riproduzione fallita*.
- **Immagini.** Quelle TMDB `original` di Stream4Me diventano `w500` (poster) e `w1280` (sfondi).
- **Home delle versioni precedenti.** Al primo avvio `home.py` sostituisce gli indirizzi delle righe scritte da Configura tutto, riconosciute una per una; il resto non si tocca. `mode=lista` funziona ancora, per le righe aggiunte a mano.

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
| `disable.startup.window` | Niente schermata di avvio della skin (4 s) |
| `disable.widgets.onback.go.back.to.position.0` | Indietro porta subito al menu |
| `enable.widgets.onup.go.back.to.last.widget` (spenta) | ↑ dalla prima riga non torna all'ultima |

Percorsi di TMDb Helper 6 usati nelle righe: `sync_ondeck` (Continua a guardare), `sync_nextepisodes`, `trakt_recommendations`, `trakt_trending`, `trakt_mostviewers`. I vecchi `trakt_watchlist` e `trakt_nextepisodes` non esistono più.

Anime e serie si dividono per paese d'origine: le righe di Serie TV hanno `exclude_key=country&exclude_value=Japan / JP`, quelle di Anime `filter_key=country&filter_value=Japan / JP` (in `tools/genera_home.py`). Il genere non basta, perché "Animation" comprende anche I Simpson o Arcane, e TMDb Helper accetta un solo filtro e una sola esclusione per lista. Il paese vale "Japan" in Continua a guardare e "JP" in altre liste, per questo si filtra su entrambi (valori separati da ` / `, confronto "contiene" senza maiuscole).

## Libreria (`libreria.py`)

- **Voce di menu.** I file della home contengono sempre la voce `libreria`. "Configura tutto" la toglie se l'impostazione `show_library` è spenta. Quando le impostazioni cambiano, il servizio (`onSettingsChanged`) mette o toglie la voce nel `mainmenu.DATA.xml` e nelle proprietà attuali (prima di Cerca), cancella l'hash di Skin Shortcuts e lancia `ReloadSkin()`: il resto del menu non viene toccato.
- **Righe.** `?mode=libreria&tipo=serie|film` chiama `list_tvshows` / `list_movies` della videoteca di Stream4Me (`specials/videolibrary.py`), toglie le voci di servizio (*Aggiorna videoteca*, *Configura*), riduce le immagini e tiene una copia come le altre righe, rifatta quando cambiano i titoli o le loro schede `.nfo`. Indirizzi e menu contestuale sono quelli della videoteca di Stream4Me.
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
- `platformcode.platformtools`: `channelImport`, `play_video`, `set_player`, `resume_playback`;
- `core.servertools.resolve_video_urls_for_playing`;
- l'azione `play_from_library` (strada di riserva).

Se un aggiornamento le cambia, il ponte mostra *"Errore: vedi kodi.log"* o una riga vuota e va adattato. Stream4Me continua comunque a funzionare da solo. Anche le righe dei siti in `righe.ROWS` possono cambiare se un sito cambia menu.
