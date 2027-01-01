# Uso quotidiano

## La home

![Home](img/home-menu.png)

- **Menu a sinistra**: Film, Serie TV, Anime, Cerca, Stream4Me, Impostazioni, Spegni. Con la [Libreria](#libreria) attiva c'è anche Libreria, tra Anime e Cerca.
- Con il menu selezionato, **→** entra nelle righe di copertine.
- Nelle righe: **↑ / ↓** cambia riga, **← / →** scorre le copertine.
- **← dalla prima copertina**, **↑ dalla prima riga** o **Indietro** riportano al menu. Non c'è il "giro" dalla prima all'ultima riga.
- **OK** su un film o un episodio lo fa partire (vedi [Guardare](#guardare-un-film-o-un-episodio)); su una serie apre la sua [scheda](#la-scheda-della-serie). Nelle righe dei siti (*Aggiunti di recente*, *Ultimi episodi*) il titolo si apre da quel sito, senza cercarlo.
- Le righe mostrano subito l'ultima copia e si aggiornano poco dopo, una alla volta: quelle di Trakt se hanno più di 20 minuti e dopo ogni video, le altre ogni 3 ore.

### Le righe

| Menu | Righe |
|---|---|
| Film | Continua a guardare · Consigliati per te · Di tendenza · StreamingCommunity - Aggiunti di recente · I più visti della settimana |
| Serie TV | Continua a guardare · Prossimi episodi · Consigliate per te · Di tendenza · StreamingCommunity - Aggiunti di recente |
| Anime | Continua a guardare · Prossimi episodi · AnimeUnity - Ultimi episodi |
| Libreria (se attiva) | Serie TV · Film |

- **Continua a guardare**: film ed episodi lasciati a metà (Trakt).
- **Prossimi episodi**: l'episodio successivo delle serie che stai guardando (Trakt).
- **Anime o Serie TV**: le serie giapponesi vanno in Anime, tutte le altre in Serie TV, così ogni serie compare in una riga sola. L'animazione occidentale (I Simpson, Arcane) resta in Serie TV; le poche serie giapponesi dal vivo finiscono in Anime. I film anime restano in Film.
- **Consigliati per te**: calcolati da Trakt in base a cosa hai visto e votato. Con pochi titoli visti possono restare vuoti per un po'.
- Le righe vuote non vengono mostrate: compaiono da sole quando hanno contenuto.
- **Cerca**: vedi [sotto](#cerca). **Stream4Me**: il menu originale di Stream4Me.

## Cerca

![Cerca](img/cerca.png)

- A sinistra la tastiera, a destra i poster di film e serie insieme. I risultati cambiano a ogni lettera, dalla seconda in poi: di solito ne bastano tre o quattro.
- **→** dall'ultima colonna della tastiera passa ai poster, **←** dalla prima colonna dei poster torna alla tastiera.
- **OK** su un film lo fa partire, su una serie apre la sua scheda. Tornando indietro ritrovi la ricerca com'era.
- **Tastiera di Kodi e voce** apre la tastiera normale, con le lettere accentate e, se la TV la prevede, la dettatura.
- **Aperti di recente**: con il campo vuoto ci sono gli ultimi 60 film e serie aperti, dal più recente. **OK** tenuto premuto su un titolo › **Togli dai titoli recenti**; per cancellarli tutti c'è **Cancella i titoli recenti** sotto la tastiera. Riguarda solo questo elenco: Trakt e la fonte ricordata non cambiano. Per non tenerlo affatto: **Impostazioni del ponte › Ricerca**.
- **OK** tenuto premuto offre anche **Scegli un'altra fonte** (film) e, con la [Libreria](#libreria) attiva, **Aggiungi alla libreria di Stream4Me**.

## Libreria

Per chi usa la videoteca di Stream4Me ("Aggiungi alla videoteca"): la voce **Libreria** del menu la mostra a poster, con una riga per le serie e una per i film. È spenta di partenza; si accende in **Impostazioni del ponte › Home › Voce Libreria nel menu** e si spegne dallo stesso punto. La voce compare o sparisce dal menu dopo qualche secondo, senza rifare la home, e le altre modifiche al menu restano.

![Libreria](img/libreria.png)

- **Aggiungere un titolo**: su un film o una serie in Film, Serie TV, Anime o Cerca tieni premuto **OK** (o il tasto menu) e scegli **Aggiungi alla libreria di Stream4Me**. Su un episodio, ad esempio in Continua a guardare, si aggiunge la sua serie. Il ponte cerca il titolo sui siti, come per guardarlo, e mostra dove l'ha trovato: per gli anime ogni stagione o parte è una voce a sé, perché sui siti sono titoli separati. Scelto il sito, il salvataggio lo fa Stream4Me, con i suoi messaggi.

  ![Aggiungi alla libreria](img/aggiungi-libreria.png)
- **Guardare**: OK sul poster apre stagioni ed episodi della videoteca di Stream4Me; da lì la scelta del video è quella di Stream4Me.
- **Togliere un titolo, segnarlo come visto, cercare nuovi episodi**: menu contestuale sul poster nella Libreria. Sono le voci della videoteca di Stream4Me.
- La videoteca è una sola: quello che aggiungi da Stream4Me compare nella Libreria e viceversa. Le righe si aggiornano da sole entro una decina di secondi.
- Senza film (o senza serie) la riga mostra una casella *Nessun film nella libreria* con le istruzioni.
- La voce **Add to library** di TMDb Helper è un'altra cosa: aggiunge il titolo alla libreria di Kodi, non a quella di Stream4Me.

## La scheda della serie

![Scheda della serie](img/scheda-serie.png)

- In alto le stagioni (**← / →**), sotto gli episodi (**↑ / ↓**). Si apre sull'episodio da vedere: quello dopo l'ultimo che hai guardato, o il primo non visto su Trakt.
- **OK** su un episodio lo fa partire. Mentre scegli, il ponte cerca già la serie sui siti.
- Alla fine del video torni alla scheda. Se l'hai visto quasi tutto (85%) sei sull'episodio successivo: basta un altro **OK**.
- Menu contestuale (**OK** tenuto premuto) su un episodio: **Scegli un'altra fonte** e, con la [Libreria](#libreria) attiva, *Aggiungi alla libreria di Stream4Me*.

## Guardare un film o un episodio

1. **OK** sul film o sull'episodio. Si apre la finestra delle fonti:

   ![Fonti](img/fonti-anime.png)

   - in alto il titolo (e per le serie *S06E01 · titolo dell'episodio*);
   - sotto, lo stato: *Cerco su 3 siti… 1 completati · 2 fonti*, poi *Ricerca completata in 7 s*;
   - ogni riga è un sito: **lingua** (ITA / Sub-ITA), **episodio** trovato e, se il sito divide la stagione in parti, quale parte (es. *Stone Ocean Parte 2 · Ep. 3*). Per i film: la qualità, es. *HD*;
   - le fonti compaiono man mano: puoi sceglierne una senza aspettare le altre.
2. Scegli una fonte e parte il video. Solo se la fonte ha più server, o più qualità, si sceglie anche quello (vedi [Qualità del video](#qualità-del-video)).

**Avvio automatico.** Non c'è niente da scegliere se il ponte conosce già la fonte: la stessa usata l'ultima volta per quel titolo. La finestra mostra *Apro StreamingCommunity · ITA…* e il video parte. **Indietro** in quel momento ferma l'avvio e lascia scegliere; un secondo Indietro chiude. Per avere sempre la scelta, o per far partire da solo anche un titolo con una fonte sola: **Impostazioni del ponte › Riproduzione**.

**Cambiare fonte.** Menu contestuale sul film o sull'episodio › **Scegli un'altra fonte**. Da lì in poi il ponte ricorda la nuova.

**Se una fonte non funziona** la finestra resta aperta, la segna *Non funziona* e se ne sceglie un'altra.

**Riprendere.** Se avevi lasciato il video a metà, una domanda propone da dove ripartire.

Casi particolari:
- **"… · scegli l'episodio"**: il sito ha la serie ma non numera gli episodi in modo affidabile. Si apre il suo elenco con l'episodio cercato già evidenziato.
- **Cerca a mano in Stream4Me** (sempre in fondo): apre la ricerca di Stream4Me con il titolo già scritto.
- **Indietro** chiude la finestra e ferma la ricerca (due volte se un video stava per partire da solo).

## Trakt

- Ogni film o episodio aperto dal ponte viene registrato su Trakt: oltre l'80% circa diventa *visto*, prima resta *in corso* e compare in **Continua a guardare**.
- I titoli aperti direttamente dalle righe di Stream4Me (es. *AnimeUnity - Ultimi episodi*) Trakt li riconosce solo dal titolo: possono non essere registrati.
- **Watchlist**: menu contestuale su un poster (tasto menu, o OK tenuto premuto) → opzioni di Trakt / sincronizzazione → watchlist.
- *Continua a guardare* e *Prossimi episodi* si aggiornano entro un minuto dalla fine di un video. Serve averne visto almeno l'1%: sotto, Trakt non lo registra.

## Rendere la ricerca più veloce

Il ponte cerca solo sui siti scelti. Di partenza sono **StreamingCommunity** per film e serie, **AnimeUnity** e **AnimeSaturn** per gli anime: "Configura tutto" li imposta la prima volta.

![Siti in cui cercare](img/siti.png)

Per cambiarli: **S4Me Ponte › Siti in cui cercare** (oppure **Impostazioni del ponte › Ricerca**), spunta i siti e premi **OK**. **Ripristina i siti predefiniti** torna a questi tre. È la stessa impostazione di *Stream4Me › Impostazioni › Ricerca › Canali inclusi nella ricerca*: cambiarla in un posto la cambia anche nell'altro.

L'elenco mostra tutti i siti che Stream4Me tiene attivi e permette di cercare, torrent esclusi: 13 nella versione 1.7.8. Stream4Me contiene i file di oltre 50 siti, ma gli autori ne hanno spenti 36 perché chiusi o non funzionanti; se ne riaccendono uno compare da solo.

Meno siti = ricerca più veloce: con i sei siti attivi in origine JoJo S06E02 richiedeva 19 s. Per gli anime due siti si completano a vicenda: AnimeSaturn trova JoJo S06E02 come "Ep. 2 di Steel Ball Run" in 4,5 s, AnimeUnity lo ha come "Ep. 1 di Steel Ball Run 2nd - 3rd Stage". Se un anime non si trova ancora, aggiungi AnimeWorld.

Per film e serie non c'è un secondo sito allo stesso livello di StreamingCommunity (prove di dicembre 2026):

| Sito | Trova i titoli | Si riproducono |
|---|---|---|
| CB01 | Sì, spesso prima di StreamingCommunity | Film recenti sì (Dune - Parte due, Oppenheimer); Inception e 3 episodi su 3 (Stranger Things, The Bear, Squid Game) no: il video su Mixdrop è stato rimosso |
| HD4ME | Solo film, non i recenti (niente Oppenheimer, Dune - Parte due, Inside Out 2) | — |

Si possono comunque aggiungere da **Siti in cui cercare**: un link rimosso dà l'errore *The file does not exist or has been deleted* e si riprova con un'altra fonte.

Tempi con i siti predefiniti, misurati sulla TV di prova (1 GB di RAM) con la 0.7.0. Le fonti compaiono man mano: si può scegliere già dalla prima.

| Titolo | Prima fonte | Tutte le fonti |
|---|---|---|
| Il Trono di Spade S03E05 | 4 s | 4 s |
| JoJo S06E01 (anime) | 2,7 s | 4,4 s |
| L'attacco dei giganti S02E03 (anime) | 5,6 s | 7 s |
| Orb S01E05 (anime) | 7 s | 7 s |

| Dal clic al video | Tempo |
|---|---|
| Inception, la prima volta | 10 s |
| Inception, le volte successive | 5–7 s |
| Episodio dalla scheda della serie | 4–5 s |
| Anime da AnimeSaturn, dopo aver scelto la fonte | 7 s |

Appena tornati alla home i tempi sono più lunghi (fino a 10 s), perché Kodi sta ricaricando tutte le righe.

## Prossimo episodio

Guardando una serie o un anime si cambia episodio senza tornare alla home, con la stessa fonte.

**In ogni momento, dal menu del video.** Premi **OK** durante il video per aprire il menu, poi:
- **⏭** (tre volte a destra dalla pausa): episodio successivo;
- **⏮** (due volte a sinistra dalla pausa): episodio precedente.

Se il telecomando ha il tasto "traccia successiva", vale come ⏭ anche senza aprire il menu.

**Verso la fine, con il pulsante.** In basso a destra compare **Prossimo episodio**: **OK** lo fa partire, **Indietro** nasconde il pulsante e il telecomando torna a comandare il video. Di serie compare 2 minuti prima della fine per gli anime (e i cartoni) e 1 minuto per le altre serie. In **Impostazioni del ponte › Riproduzione** si sceglie da 30 secondi a 5 minuti, o *Mai*: ⏭ e ⏮ funzionano comunque.

Se *Parti subito con l'ultima fonte* è spento, si apre la finestra delle fonti. Questi tasti non cambiano episodio nei video aperti dalle righe di Stream4Me e dalla Libreria, né quando l'episodio dopo non è ancora uscito.

## Qualità del video

Si sceglie dall'ultima riga della finestra delle fonti, tenendo premuto **OK** su una fonte, o in **Impostazioni del ponte › Riproduzione**. Vale per tutti i titoli, finché non la cambi. Se il video parte da solo, la finestra si apre con **Scegli un'altra fonte** nel menu contestuale.

| Scelta | Cosa fa |
|---|---|
| Automatica | Decide Kodi: parte in base alla velocità misurata, può cambiare durante il video e non supera la risoluzione dello schermo. |
| Chiedi ogni volta | Prima del video mostra le risoluzioni disponibili. Dopo 10 secondi senza risposta prende la migliore per lo schermo. |
| Massima, 4K, 2K, Full HD, HD, Bassa | Sempre la più alta disponibile entro quel limite (con 4K, se il sito arriva al Full HD, parte il Full HD), fissa per tutto il video. Con una connessione lenta il video può fermarsi a caricare. |

Cosa offrono i siti (visto a gennaio 2027; per ora il 2K e il 4K non li abbiamo trovati, le voci servono per quando ci saranno):
- **StreamingCommunity**: 480p e 720p. Il Full HD il sito lo riserva ai suoi abbonati Premium, quindi qui non compare.
- **AnimeUnity**: fino a 1080p.
- **AnimeSaturn**: un file solo per episodio, a volte a bassa risoluzione (le serie vecchie anche 480p). Se si vede male, scegli AnimeUnity.
- Nei video protetti (RaiPlay, Mediaset, Discovery+) dal Full HD in su decide Kodi in base allo schermo, perché non tutti i dispositivi li riproducono.

## Impostazioni del ponte

**S4Me Ponte › Impostazioni del ponte** (o menu contestuale sull'addon › *Impostazioni*):

![Impostazioni del ponte](img/impostazioni-ponte.png)

| Sezione | Voce | Cosa fa |
|---|---|---|
| Riproduzione | Qualità del video | Automatica di serie. Vedi [Qualità del video](#qualità-del-video). |
| Riproduzione | Parti subito con l'ultima fonte usata per lo stesso titolo | Attivo di serie. Spento, la finestra delle fonti aspetta sempre la tua scelta. |
| Riproduzione | Parti subito anche se si trova una fonte sola | Spento di serie. |
| Riproduzione | Pulsante Prossimo episodio, prima della fine | Automatico di serie. Vedi [Prossimo episodio](#prossimo-episodio). |
| Ricerca | Siti in cui cercare | Sceglie i siti usati dalla finestra delle fonti. |
| Ricerca | Ripristina i siti predefiniti | StreamingCommunity, AnimeUnity e AnimeSaturn. |
| Ricerca | Ricorda i titoli aperti e mostrali in Cerca | Attivo di serie. Spento, Cerca parte vuota e non si registra più niente. |
| Home | Voce Libreria nel menu | Mette o toglie la [Libreria](#libreria) tra Anime e Cerca. Spenta di serie. |
| Aggiornamenti | Controlla e installa gli aggiornamenti all'avvio di Kodi | Attivo di serie: un minuto e mezzo dopo l'avvio il ponte controlla le release su GitHub e installa la nuova versione (vedi sotto). |
| Aggiornamenti | Controlla adesso | Lo stesso controllo, subito, con l'esito a schermo. |
| Configurazione | Configura tutto, Collega Trakt | Le stesse voci del menu del ponte. |

### Aggiornamenti automatici

Circa un minuto e mezzo dopo l'avvio di Kodi (per non rallentare il caricamento della home) il ponte legge l'ultima release di [questa repo](https://github.com/Lurpigi/kodi-stile-stremio/releases). Se è più nuova di quella installata scarica lo zip, controlla che il suo SHA-256 sia quello pubblicato nella release e lo installa al posto della versione attuale; poi compare la notifica *Aggiornato alla versione …*. Le modifiche valgono dalla ricerca successiva, senza riavviare.

Se la release cambia la home, la nuova home arriva solo rilanciando **Configura tutto**: lo dice la nota della versione. Fa eccezione la 0.7.0, che al primo avvio porta da sola le righe esistenti alle nuove (una copia dei file di prima resta accanto, con estensione `.prima-0.7`).

Per controllare subito: **Impostazioni del ponte › Aggiornamenti › Controlla adesso**. Se GitHub non risponde (rete assente) il controllo riprova all'avvio successivo; si può sempre aggiornare a mano come spiegato in [installazione.md](installazione.md#da-kodi-già-configurato-aggiornamento-del-ponte).

Provato sulla TV l'11 dicembre 2026: da 0.5.1 a 0.5.2 da solo, 90 s dopo l'avvio, con i file installati identici allo zip della release.
