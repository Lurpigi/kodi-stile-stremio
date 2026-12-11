# Problemi e soluzioni

Per quasi tutto, il primo posto da guardare è il log di Kodi: **Impostazioni › Sistema › Registrazione** oppure il file `kodi.log` (su Android in `/sdcard/Android/data/org.xbmc.kodi/files/.kodi/temp/`). Le righe del ponte iniziano con `[s4me.bridge]`.

## Installazione

| Problema | Causa | Soluzione |
|---|---|---|
| "Installa da file zip" è grigio o dà errore | *Sorgenti sconosciute* spento | Passo 3 di [installazione.md](installazione.md). |
| Installando il ponte: *dipendenza mancante* | Stream4Me non installato | Installa prima Stream4Me (passo 5). |
| Configura tutto: *Manca il repository di jurialmunkey* | Passo 6 saltato | Installa `repository.jurialmunkey-x.y.zip` e rilancia. |
| Configura tutto: *TMDb Helper è alla versione 5…* | TMDb Helper preso dal repository ufficiale | Con il repository di jurialmunkey installato: **Add-on › Aggiornamenti disponibili**, oppure disinstalla TMDb Helper e rilancia Configura tutto. |
| Configura tutto: *… non è stato installato* | Rete o repository non raggiungibile, oppure hai risposto No | Installalo da **Add-on › Installa da repository** e rilancia. |
| La skin torna a Estuary dopo Configura tutto | La domanda "Mantenere la skin?" non ha avuto risposta | Rilancia Configura tutto, oppure scegli la skin a mano in **Impostazioni › Interfaccia › Skin** e rispondi Sì. |
| La home è quella vecchia | La skin non ha ricostruito la home | Riavvia Kodi. Se resta: rilancia Configura tutto. |

## Home

| Problema | Causa | Soluzione |
|---|---|---|
| Kodi si chiude da solo sulla home | RAM esaurita (TV da 1 GB) | Non aggiungere righe oltre le 5 per voce; righe di Stream4Me sempre tramite il ponte (`mode=lista`); TMDb Helper con artwork *Media*. |
| Righe "Consigliati", "Prossimi episodi", "Continua a guardare" assenti | Trakt non collegato o account senza cronologia | **S4Me Ponte › Collega Trakt**; guarda qualche titolo fino alla fine. I consigliati richiedono un po' di cronologia o voti. |
| Riga di StreamingCommunity/AnimeUnity vuota | Il sito ha cambiato indirizzo o menu | Aggiorna Stream4Me; se resta vuota, l'elemento in `tools/s4me_liste.json` va ricavato di nuovo ([sviluppo.md](sviluppo.md)). |
| Nessun poster, solo titoli | TMDB lento o non raggiungibile | Riprova più tardi; controlla la connessione. |
| Accesa la Libreria, notifica *Esegui prima "Configura tutto"* | La home non è quella del ponte | Rilancia Configura tutto: la voce resta, perché l'impostazione è accesa. |
| Manca *Aggiungi alla libreria di Stream4Me* nel menu contestuale | Libreria spenta, oppure l'elemento è di Stream4Me (righe "Aggiunti di recente", "Ultimi episodi") | Accendi la Libreria. Sugli elementi di Stream4Me c'è già la sua voce *Aggiungi alla videoteca*. |
| Aggiungendo una serie, Stream4Me chiede quale numerazione usare | Stream4Me non riconosce stagione ed episodio nei titoli del sito | Scegli *Original* (le stagioni di TMDB). È la stessa domanda che fa dal suo menu. |

## Uscita e avvio

| Problema | Causa | Soluzione |
|---|---|---|
| Uscendo da Kodi (Spegni › Esci) la TV resta ferma qualche secondo, e riaprendo subito Kodi sembra bloccato | Fino alla 0.4.0 il ponte restava in memoria dopo ogni ricerca e Kodi doveva ucciderlo in chiusura | Corretto nella 0.5.0: Kodi si chiude in circa 6 s. Se succede ancora, cerca `didn't stop in 5 seconds` nel log e segnala quale addon è. |
| Dopo l'accensione le righe ci mettono 30–50 s a riempirsi | La skin carica tutte le righe di tutte le voci di menu insieme, tre alla volta; su una TV lenta ogni riga di TMDb Helper costa 8–20 s | Normale sulla TV da 1 GB. Le righe di Stream4Me partono dalla cache del ponte; le altre restano in cache 24 ore e le volte successive sono immediate. Una TV più veloce riduce molto questo tempo. |

## Ricerca e riproduzione

| Problema | Causa | Soluzione |
|---|---|---|
| Riproduci apre un elenco di player invece della finestra delle fonti | Player predefinito non impostato | Rilancia Configura tutto, oppure in TMDb Helper › Impostazioni › Player scegli *Stream4Me* per film ed episodi. |
| Ricerca completata · 0 fonti | Nessun sito attivo ha il titolo, o lo chiama in modo molto diverso | Usa **Cerca a mano in Stream4Me** in fondo alla finestra. |
| Fonte "… · scegli l'episodio" | Il sito non numera gli episodi in modo affidabile | Scegli dall'elenco: l'episodio cercato è già evidenziato. |
| Episodio sbagliato su un sito | Numerazione insolita del sito | Segnala titolo, stagione, episodio e sito con le righe `[s4me.bridge]` del log. Nel frattempo scegli un'altra fonte. |
| Ricerca lenta | Molti siti attivi, o serie con moltissimi episodi | **S4Me Ponte › Siti in cui cercare**: lascia solo i siti che usi. Le fonti compaiono comunque appena pronte. |
| Un anime non si trova (0 fonti) | Nessuno dei siti scelti lo ha, o lo divide in stagioni diverse da TMDB | Aggiungi AnimeWorld in **Siti in cui cercare**, oppure **Cerca a mano in Stream4Me**. |
| Notifica *Errore: vedi kodi.log* | Errore nel ponte o in un sito | Cerca `Traceback` vicino alle righe `[s4me.bridge]`. |
| Dopo la scelta della fonte non succede nulla | Il sito non risponde o non ha server validi | Torna indietro e scegli un'altra fonte. |
| *Unexpected error on server mixdrop: The file does not exist or has been deleted* | Il video è stato rimosso dall'hosting (capita spesso con CB01, soprattutto per le serie) | Riapri il titolo e scegli un'altra fonte; se succede sempre con lo stesso sito, toglilo da **Siti in cui cercare**. |

## Trakt

| Problema | Causa | Soluzione |
|---|---|---|
| Un titolo guardato non compare su Trakt | Guardato meno dell'80% (resta "in corso"), oppure aperto da una riga di Stream4Me | Normale: compare in "Continua a guardare". Apri i titoli dalle schede di TMDb Helper per la registrazione completa. |
| *Trakt authorization could not be completed… paused for five minutes* | Codice non inserito in tempo o annullato | Aspetta 5 minuti e rilancia **Collega Trakt**. Le autorizzazioni già valide non si perdono. |
| Errore `Invalid setting type` di TMDb Helper nel log | Errore interno di TMDb Helper quando cambiano le sue impostazioni | Innocuo: non blocca nulla. |

## Errori innocui nel log

| Messaggio | Da dove viene |
|---|---|
| `can only concatenate str (not "NoneType")` in `plugin.video.s4me/service.py`, `move_videolibrary` | Servizio di Stream4Me: va in errore quando cambia un'impostazione e la libreria di Stream4Me non è configurata. Fino alla 0.4.0 compariva a ogni ricerca del ponte; dalla 0.5.0 il ponte non cambia più impostazioni durante la ricerca. Non blocca nulla. |
| `update check failed: …` | Il controllo aggiornamenti non ha raggiunto GitHub (rete assente o GitHub non disponibile). Riprova all'avvio successivo. |
| `get_ua_list` con `Traceback` all'avvio | Servizio di Stream4Me (aggiornamento degli user agent). Non blocca nulla. |
| `GetDirectory - Error getting plugin://plugin.video.themoviedb.helper/?info=trakt_recommendations…` | Riga personale vuota (Trakt senza dati): la skin la nasconde. |
