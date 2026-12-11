# Uso quotidiano

## La home

![Home](img/home-menu.png)

- **Menu a sinistra**: Film, Serie TV, Anime, Cerca, Stream4Me, Impostazioni, Spegni. Con la [Libreria](#libreria) attiva c'è anche Libreria, tra Anime e Cerca.
- Con il menu selezionato, **→** entra nelle righe di copertine.
- Nelle righe: **↑ / ↓** cambia riga, **← / →** scorre le copertine.
- **← dalla prima copertina**, **↑ dalla prima riga** o **Indietro** riportano al menu. Non c'è il "giro" dalla prima all'ultima riga.
- **OK** su un poster apre la scheda (TMDb Helper) o, per le righe di Stream4Me, direttamente la scelta del server.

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
- **Cerca**: ricerca di TMDb Helper (film, serie, persone). **Stream4Me**: il menu originale di Stream4Me.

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

## Guardare un film o un episodio

1. Apri la scheda dal poster. Per le serie scegli stagione ed episodio.
2. **Riproduci**. Si apre la finestra delle fonti:

   ![Fonti](img/fonti-anime.png)

   - in alto il titolo (e per le serie *S06E01 · titolo dell'episodio*);
   - sotto, lo stato: *Cerco su 6 siti… 3 completati · 4 fonti*, poi *Ricerca completata in 14 s*;
   - ogni riga è un sito: **lingua** (ITA / Sub-ITA), **episodio** trovato e, se il sito divide la stagione in parti, quale parte (es. *Stone Ocean Parte 2 · Ep. 3*). Per i film: la qualità, es. *HD*;
   - le fonti compaiono man mano: puoi sceglierne una senza aspettare le altre.
3. Scegli una fonte: Stream4Me mostra i server disponibili (*Choose an option*). Scegline uno e parte il video.

Casi particolari:
- **"… · scegli l'episodio"**: il sito ha la serie ma non numera gli episodi in modo affidabile. Si apre il suo elenco con l'episodio cercato già evidenziato.
- **Cerca a mano in Stream4Me** (sempre in fondo): apre la ricerca di Stream4Me con il titolo già scritto.
- **Indietro** chiude la finestra e ferma la ricerca.

## Trakt

- Ogni film o episodio aperto da **Riproduci** viene registrato su Trakt: oltre l'80% circa diventa *visto*, prima resta *in corso* e compare in **Continua a guardare**.
- I titoli aperti direttamente dalle righe di Stream4Me (es. *AnimeUnity - Ultimi episodi*) Trakt li riconosce solo dal titolo: possono non essere registrati.
- **Watchlist**: menu contestuale su un poster (tasto menu, o OK tenuto premuto) → opzioni di Trakt / sincronizzazione → watchlist.
- Le righe di TMDb Helper si aggiornano periodicamente, non all'istante.

## Rendere la ricerca più veloce

Il ponte cerca solo sui siti scelti. Di partenza sono **StreamingCommunity** per film e serie, **AnimeUnity** e **AnimeSaturn** per gli anime: "Configura tutto" li imposta la prima volta.

![Siti in cui cercare](img/siti.png)

Per cambiarli: **S4Me Ponte › Siti in cui cercare** (oppure **Impostazioni del ponte › Ricerca**), spunta i siti e premi **OK**. **Ripristina i siti predefiniti** torna a questi tre. È la stessa impostazione di *Stream4Me › Impostazioni › Ricerca › Canali inclusi nella ricerca*: cambiarla in un posto la cambia anche nell'altro.

Meno siti = ricerca più veloce: con i sei siti attivi in origine JoJo S06E02 richiedeva 19 s. Per gli anime due siti si completano a vicenda: AnimeSaturn trova JoJo S06E02 come "Ep. 2 di Steel Ball Run" in 4,5 s, AnimeUnity lo ha come "Ep. 1 di Steel Ball Run 2nd - 3rd Stage". Se un anime non si trova ancora, aggiungi AnimeWorld.

Per film e serie non c'è un secondo sito allo stesso livello di StreamingCommunity (prove di dicembre 2026):

| Sito | Trova i titoli | Si riproducono |
|---|---|---|
| CB01 | Sì, spesso prima di StreamingCommunity | Film recenti sì (Dune - Parte due, Oppenheimer); Inception e 3 episodi su 3 (Stranger Things, The Bear, Squid Game) no: il video su Mixdrop è stato rimosso |
| HD4ME | Solo film, non i recenti (niente Oppenheimer, Dune - Parte due, Inside Out 2) | — |

Si possono comunque aggiungere da **Siti in cui cercare**: un link rimosso dà l'errore *The file does not exist or has been deleted* e si riprova con un'altra fonte.

Tempi con i siti predefiniti, misurati sulla TV di prova (1 GB di RAM). Le fonti compaiono man mano: si può scegliere già dalla prima.

| Titolo | Prima fonte | Tutte le fonti |
|---|---|---|
| Inception, Dune - Parte due (film) | 1,5–3,5 s | 1,5–3,5 s |
| Stranger Things S04E01, Breaking Bad S02E05 | 20 s | 20 s |
| JoJo S06E02 (anime) | 4,5 s (AnimeSaturn) | 9 s |
| Frieren S01E05 | 4 s | 6 s |
| One Piece S01E10 (oltre 1000 episodi) | 15 s | 45 s |

## Impostazioni del ponte

**S4Me Ponte › Impostazioni del ponte** (o menu contestuale sull'addon › *Impostazioni*):

![Impostazioni del ponte](img/impostazioni-ponte.png)

| Sezione | Voce | Cosa fa |
|---|---|---|
| Ricerca | Siti in cui cercare | Sceglie i siti usati dalla finestra delle fonti. |
| Ricerca | Ripristina i siti predefiniti | StreamingCommunity, AnimeUnity e AnimeSaturn. |
| Home | Voce Libreria nel menu | Mette o toglie la [Libreria](#libreria) tra Anime e Cerca. Spenta di serie. |
| Aggiornamenti | Controlla e installa gli aggiornamenti all'avvio di Kodi | Attivo di serie: un minuto e mezzo dopo l'avvio il ponte controlla le release su GitHub e installa la nuova versione (vedi sotto). |
| Aggiornamenti | Controlla adesso | Lo stesso controllo, subito, con l'esito a schermo. |
| Configurazione | Configura tutto, Collega Trakt | Le stesse voci del menu del ponte. |

### Aggiornamenti automatici

Circa un minuto e mezzo dopo l'avvio di Kodi (per non rallentare il caricamento della home) il ponte legge l'ultima release di [questa repo](https://github.com/Lurpigi/kodi-stile-stremio/releases). Se è più nuova di quella installata scarica lo zip, controlla che il suo SHA-256 sia quello pubblicato nella release e lo installa al posto della versione attuale; poi compare la notifica *Aggiornato alla versione …*. Le modifiche valgono dalla ricerca successiva, senza riavviare.

Se la release cambia la home, la nuova home arriva solo rilanciando **Configura tutto**: lo dice la nota della versione.

Per controllare subito: **Impostazioni del ponte › Aggiornamenti › Controlla adesso**. Se GitHub non risponde (rete assente) il controllo riprova all'avvio successivo; si può sempre aggiornare a mano come spiegato in [installazione.md](installazione.md#da-kodi-già-configurato-aggiornamento-del-ponte).

Provato sulla TV l'11 dicembre 2026: da 0.5.1 a 0.5.2 da solo, 90 s dopo l'avvio, con i file installati identici allo zip della release.
