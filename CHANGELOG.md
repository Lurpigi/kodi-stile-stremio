# Novità

## S4Me Ponte 0.9.0

- **Episodio successivo e precedente dal menu del video**: durante una serie o un anime i tasti ⏭ e ⏮ del menu del lettore passano in ogni momento all'episodio dopo o a quello prima, con la stessa fonte e senza tornare alla home.
- **Pulsante Prossimo episodio** verso la fine: **OK** passa all'episodio dopo, **Indietro** lo nasconde. Compare 2 minuti prima della fine per gli anime e 1 minuto per le altre serie; il tempo si cambia, o il pulsante si spegne, in Impostazioni del ponte › Riproduzione.
- Al prossimo episodio si passa solo se esiste ed è già uscito.
- Nuova icona.
- Per il tasto ⏮ il ponte cambia una riga della skin Arctic: Zephyr - Reloaded (la skin si ricarica da sola al primo avvio). Fuori dagli episodi aperti dal ponte il tasto fa quello di prima.

## S4Me Ponte 0.8.0

- **Qualità del video**: si può scegliere tra Automatica (come prima), Chiedi ogni volta, Massima, 4K, 2K, Full HD, HD e Bassa. Si cambia dalla finestra delle fonti (ultima riga, o **OK** tenuto premuto) e in Impostazioni del ponte › Riproduzione.
- In Automatica è Kodi a scegliere: misura la velocità della connessione e non supera la risoluzione dello schermo, quindi a volte l'immagine è meno nitida. Con una qualità fissa resta la stessa per tutto il video.
- Vale per i siti che danno più risoluzioni (StreamingCommunity, AnimeUnity, RaiPlay…). Chi ha un file solo, come AnimeSaturn, non lascia scelta.

## S4Me Ponte 0.7.0

Dal clic al video in molto meno tempo e con meno passaggi.

- **Video diretto**: il ponte apre il video da solo, senza riavviare Stream4Me e senza la finestra *Choose an option* quando c'è una sola qualità. Mentre scegli la fonte, la prima si prepara già.
- **Ricorda la serie**: l'episodio successivo parte con il sito e la lingua dell'ultima volta, senza ricerca e senza scelta. **Indietro** ferma l'avvio e lascia scegliere; per cambiare in seguito c'è **Scegli un'altra fonte** nel menu contestuale. Si può spegnere in Impostazioni del ponte › Riproduzione, dove si può anche far partire da solo un titolo con una fonte sola (spento di serie).
- **Scheda unica della serie**: stagioni ed episodi nella stessa finestra, con i visti di Trakt, già sull'episodio da vedere. Finito un episodio si torna lì, sul successivo.
- **Ricerca più leggera**: si scarica solo la stagione che serve e gli anime si cercano anche con il titolo inglese e giapponese.
- **Home subito pronta**: tutte le righe si mostrano dall'ultima copia e si aggiornano dopo, una alla volta. Anche le righe della Libreria.
- **Avvio più rapido**: aprendo Kodi i poster arrivano in metà tempo. Le righe già pronte si disegnano senza caricare il resto del ponte, il servizio aspetta che la home sia piena e la schermata di avvio della skin (4 s) non c'è più.
- **Cerca nuova**: tastiera a sinistra e risultati a poster a destra, che cambiano a ogni lettera, film e serie insieme.
- **Titoli aperti di recente**: con il campo vuoto, Cerca mostra gli ultimi 60 film e serie aperti. Si tolgono uno alla volta (menu contestuale) o tutti insieme. Si può spegnere in Impostazioni del ponte › Ricerca.
- **Continua a guardare si aggiorna dopo ogni video**: prima un episodio appena iniziato poteva comparire anche dopo mezz'ora, perché TMDb Helper rilegge Trakt al massimo ogni 10 minuti.
- **Corretto un arresto di Kodi** aprendo o chiudendo la scheda di una serie o la finestra delle fonti: TMDb Helper poteva leggere la finestra mentre veniva distrutta. Ora il ponte la chiude subito e la distrugge qualche secondo dopo.
- La home esistente passa da sola alle righe nuove al primo avvio: non serve rilanciare Configura tutto, e le righe aggiunte a mano restano.
- La domanda "Riprendi da…" arriva una volta sola.

| Sulla TV di prova (1 GB di RAM) | 0.6.0 | 0.7.0 |
|---|---|---|
| Inception, da OK al video | 28 s | 10 s la prima volta, 5–7 s le successive |
| Il Trono di Spade S03E05, ricerca | 30 s | 4 s |
| Orb S01E05 (anime), ricerca | nessuna fonte | 2 fonti in 7 s |
| Riga della home | diversi secondi | meno di mezzo secondo |

| Dall'apertura di Kodi, sulla stessa TV | Prima di questa modifica | 0.7.0 |
|---|---|---|
| Prima riga di Film con i poster | 27 s | 14 s |
| Tutte le righe | 36 s | 18 s |

Il primo avvio dopo l'aggiornamento è più lento (circa un minuto), perché le righe vanno preparate da capo.

## S4Me Ponte 0.6.0

- **Libreria**: nuova voce di menu, tra Anime e Cerca, con la videoteca di Stream4Me a poster (una riga per le serie e una per i film). Si accende e si spegne in Impostazioni del ponte › Home; è spenta di serie.
- **Aggiungi alla libreria di Stream4Me** nel menu contestuale di film, serie ed episodi (con la Libreria attiva): il ponte trova il titolo sui siti, si sceglie dove, e Stream4Me lo salva. Si toglie dal menu contestuale nella Libreria.
- Le righe della Libreria si aggiornano da sole quando cambia la videoteca, anche da Stream4Me.
- Provato sulla TV: Dexter: Resurrection aggiunta dalla riga Di tendenza, episodio 1 avviato dalla Libreria, poi tolta; lo stesso per un film.
- Per avere la voce non serve rifare la home: basta accendere l'impostazione (dopo aver aggiornato il ponte).

## S4Me Ponte 0.5.2

- **Anime separati dalle serie**: Continua a guardare e Prossimi episodi delle serie giapponesi stanno ora nel menu Anime, quelli di tutte le altre serie in Serie TV. Si divide per paese d'origine e non per genere, così l'animazione occidentale (I Simpson, Arcane) resta in Serie TV.
- La home cambia solo riaprendo **Configura tutto** (la home precedente resta in copia `.bak`).
- La repo è pubblica: gli aggiornamenti automatici funzionano. Provato sulla TV: da 0.5.1 a 0.5.2 da solo all'avvio di Kodi.

## S4Me Ponte 0.5.1

- **AnimeSaturn tra i siti predefiniti**, insieme a StreamingCommunity e AnimeUnity. Divide le stagioni in modo diverso da AnimeUnity e trova episodi che l'altro non ha (JoJo S06E02 in 4,5 s).
- Per film e serie resta il solo StreamingCommunity: CB01 trova gli stessi titoli, ma i suoi link Mixdrop erano rimossi per 3 episodi su 3 e 1 film su 3; HD4ME non ha i film recenti. Dettagli in [uso.md](docs/uso.md#rendere-la-ricerca-più-veloce).
- Chi ha già usato Configura tutto mantiene la sua scelta: per i nuovi predefiniti, **Impostazioni del ponte › Ripristina i siti predefiniti**.

## S4Me Ponte 0.5.0

- **Uscita da Kodi senza blocchi**: dopo una ricerca il ponte restava in memoria (database di Stream4Me mai chiuso) fino all'uscita, quando Kodi doveva ucciderlo. Ora si chiude da solo; Kodi esce in circa 6 s.
- **Righe di Stream4Me in cache**: si mostrano subito dall'ultima copia e si aggiornano dopo; AnimeUnity da 9,7 s a 1,5 s.
- **Impostazioni del ponte**: siti in cui cercare, ripristino dei predefiniti, aggiornamenti.
- **Siti predefiniti** StreamingCommunity e AnimeUnity, impostati la prima volta da Configura tutto (JoJo: da 19 s su 6 siti a 7 s su 2).
- **Aggiornamenti automatici** dalle release di GitHub, con verifica SHA-256 (servono la repo pubblica e il file `.sha256` nella release).
- La ricerca non cambia più l'impostazione *Cerca informazioni su TMDB* di Stream4Me (niente più errore `move_videolibrary` a ogni ricerca, righe caricate nel frattempo complete).
- Anime con parti tipo "2nd Stage": AnimeUnity trova direttamente JoJo Steel Ball Run S06E02; etichetta "Ep. 1 di Steel Ball Run 2nd - 3rd Stage".
- Il tempo "Ricerca completata in N s" non continua più a salire mentre la finestra resta aperta.

## S4Me Ponte 0.4.0

- **Configura tutto**: su un Kodi pulito installa TMDb Helper, skin Arctic Zephyr - Reloaded, Skin Shortcuts e Trakt; imposta player, home, skin (menu a sinistra) e `advancedsettings.xml`.
- **Collega Trakt**: le due autorizzazioni (TMDb Helper e scrobbling) in un'unica voce.
- Menu dell'addon (Configura tutto, Collega Trakt, Apri Stream4Me) e icona.
- Home: menu verticale a sinistra; ← o Indietro riportano al menu; nessun giro dalla prima all'ultima riga.
- Nuove righe **Continua a guardare** in Film e Serie TV.
- Stagione, episodio e serie vengono passati a Kodi durante la riproduzione: Trakt ora registra anche gli episodi degli anime (prima li scambiava per film).
- Provato su Kodi 21.3.

## S4Me Ponte 0.3.0

- Ricerca nuova: siti interrogati in parallelo, risultati riconosciuti dai titoli TMDB (anche titoli alternativi e nomi delle stagioni), poche richieste a TMDB. JoJo S06E01: da 79 s a 14 s.
- Finestra delle fonti che si riempie man mano, con logo, lingua e episodio già trovato.
- Anime divisi in parti ("Stone Ocean Parte 2"): episodio calcolato; se non è sicuro chiede di sceglierlo.
- Esclusi i canali torrent.

## S4Me Ponte 0.2.0

- Righe di Stream4Me per la home con immagini ridotte (`mode=lista`), per le TV con 1 GB di RAM.

## S4Me Ponte 0.1.0

- Primo ponte TMDb Helper → Stream4Me (ricerca globale di Stream4Me).
