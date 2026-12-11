# Novità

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
