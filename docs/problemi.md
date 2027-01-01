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
| Kodi si chiude da solo sulla home | RAM esaurita (TV da 1 GB) | Non aggiungere righe oltre le 5 per voce; righe di Stream4Me sempre tramite il ponte (`mode=riga` o `mode=lista`); TMDb Helper con artwork *Media*. |
| Kodi si chiude aprendo o chiudendo una scheda o la finestra delle fonti | TMDb Helper leggeva la finestra del ponte mentre veniva distrutta | Corretto nella 0.7.0. Se succede ancora, segnalalo con l'uscita di `adb logcat -d -b crash`. |
| Righe "Consigliati", "Prossimi episodi", "Continua a guardare" assenti | Trakt non collegato o account senza cronologia | **S4Me Ponte › Collega Trakt**; guarda qualche titolo fino alla fine. I consigliati richiedono un po' di cronologia o voti. |
| Riga di StreamingCommunity/AnimeUnity vuota | Il sito ha cambiato indirizzo o menu | Aggiorna Stream4Me; se resta vuota, la riga in `righe.py` (`ROWS`) va corretta ([sviluppo.md](sviluppo.md#aggiungere-una-riga-di-stream4me)). |
| Nessun poster, solo titoli | TMDB lento o non raggiungibile | Riprova più tardi; controlla la connessione. |
| Accesa la Libreria, notifica *Esegui prima "Configura tutto"* | La home non è quella del ponte | Rilancia Configura tutto: la voce resta, perché l'impostazione è accesa. |
| Manca *Aggiungi alla libreria di Stream4Me* nel menu contestuale | Libreria spenta, oppure l'elemento è di Stream4Me (righe "Aggiunti di recente", "Ultimi episodi") | Accendi la Libreria. Sugli elementi di Stream4Me c'è già la sua voce *Aggiungi alla videoteca*. |
| Aggiungendo una serie, Stream4Me chiede quale numerazione usare | Stream4Me non riconosce stagione ed episodio nei titoli del sito | Scegli *Original* (le stagioni di TMDB). È la stessa domanda che fa dal suo menu. |

## Uscita e avvio

| Problema | Causa | Soluzione |
|---|---|---|
| Uscendo da Kodi (Spegni › Esci) la TV resta ferma qualche secondo, e riaprendo subito Kodi sembra bloccato | Fino alla 0.4.0 il ponte restava in memoria dopo ogni ricerca e Kodi doveva ucciderlo in chiusura | Corretto nella 0.5.0: Kodi si chiude in circa 6 s. Se succede ancora, cerca `didn't stop in 5 seconds` nel log e segnala quale addon è. |
| All'apertura di Kodi i poster ci mettono 15–20 s | La skin carica tutte le righe di tutte le voci di menu insieme, tre alla volta, mentre partono anche gli altri addon | Normale sulla TV da 1 GB (fino alla 0.6.0 erano 30 s e più). Il primo avvio dopo un aggiornamento può richiedere circa un minuto, perché le righe vanno preparate da capo. |
| La home ha ancora le righe vecchie dopo l'aggiornamento alla 0.7.0 | Le righe erano state modificate a mano, o la home non è quella di Configura tutto | Rilancia Configura tutto. |

## Ricerca e riproduzione

| Problema | Causa | Soluzione |
|---|---|---|
| Il video parte da solo, ma vuoi un altro sito o un'altra lingua | Il ponte usa la fonte dell'ultima volta | **Indietro** mentre dice *Apro…*, oppure menu contestuale › **Scegli un'altra fonte**. Per avere sempre la scelta: Impostazioni del ponte › Riproduzione. |
| Riproduci apre un elenco di player invece della finestra delle fonti | Player predefinito non impostato | Rilancia Configura tutto, oppure in TMDb Helper › Impostazioni › Player scegli *Stream4Me* per film ed episodi. |
| Ricerca completata · 0 fonti | Nessun sito attivo ha il titolo, o lo chiama in modo molto diverso | Usa **Cerca a mano in Stream4Me** in fondo alla finestra. |
| Fonte "… · scegli l'episodio" | Il sito non numera gli episodi in modo affidabile | Scegli dall'elenco: l'episodio cercato è già evidenziato. |
| Episodio sbagliato su un sito | Numerazione insolita del sito | Segnala titolo, stagione, episodio e sito con le righe `[s4me.bridge]` del log. Nel frattempo scegli un'altra fonte. |
| Ricerca lenta | Molti siti attivi, o serie con moltissimi episodi | **S4Me Ponte › Siti in cui cercare**: lascia solo i siti che usi. Le fonti compaiono comunque appena pronte. |
| Un anime non si trova (0 fonti) | Nessuno dei siti scelti lo ha, o lo divide in stagioni diverse da TMDB | Aggiungi AnimeWorld in **Siti in cui cercare**, oppure **Cerca a mano in Stream4Me**. |
| Notifica *Errore: vedi kodi.log* | Errore nel ponte o in un sito | Cerca `Traceback` vicino alle righe `[s4me.bridge]`. |
| La fonte diventa *Non funziona* | Il sito non risponde, o il video è stato rimosso | Scegline un'altra: la finestra resta aperta. |
| Il video si vede poco nitido | Con la qualità Automatica Kodi può scegliere una risoluzione bassa; oppure il sito ha solo quella | Imposta **Qualità del video** su *Massima* ([uso.md](uso.md#qualità-del-video)) o prova un'altra fonte. |
| Con la qualità Massima o Full HD il video si ferma a caricare | Connessione o TV non abbastanza veloci | Scegli *HD (720p)* o *Automatica*. |
| Compare *Choose an option* di Stream4Me e l'avvio è lento | La riproduzione diretta è andata in errore e il ponte è passato a quella di riserva, spesso dopo un aggiornamento di Stream4Me | Scegli il server: il video parte. Segnalalo con le righe del log dopo `play inside the bridge failed`. |
| *Unexpected error on server mixdrop: The file does not exist or has been deleted* | Il video è stato rimosso dall'hosting (capita spesso con CB01, soprattutto per le serie) | Riapri il titolo e scegli un'altra fonte; se succede sempre con lo stesso sito, toglilo da **Siti in cui cercare**. |

## Trakt

| Problema | Causa | Soluzione |
|---|---|---|
| Un titolo guardato non compare su Trakt | Guardato meno dell'80% (resta "in corso"), oppure aperto da una riga di Stream4Me | Normale: compare in "Continua a guardare". Apri i titoli dalle altre righe, dalla scheda della serie o da Cerca per la registrazione completa. |
| *Trakt authorization could not be completed… paused for five minutes* | Codice non inserito in tempo o annullato | Aspetta 5 minuti e rilancia **Collega Trakt**. Le autorizzazioni già valide non si perdono. |
| Errore `Invalid setting type` di TMDb Helper nel log | Errore interno di TMDb Helper quando cambiano le sue impostazioni | Innocuo: non blocca nulla. |

## Errori innocui nel log

| Messaggio | Da dove viene |
|---|---|
| `can only concatenate str (not "NoneType")` in `plugin.video.s4me/service.py`, `move_videolibrary` | Servizio di Stream4Me: va in errore quando cambia un'impostazione e la libreria di Stream4Me non è configurata. Fino alla 0.4.0 compariva a ogni ricerca del ponte; dalla 0.5.0 il ponte non cambia più impostazioni durante la ricerca. Non blocca nulla. |
| `update check failed: …` | Il controllo aggiornamenti non ha raggiunto GitHub (rete assente o GitHub non disponibile). Riprova all'avvio successivo. |
| `get_ua_list` con `Traceback` all'avvio | Servizio di Stream4Me (aggiornamento degli user agent). Non blocca nulla. |
| `GetDirectory - Error getting plugin://plugin.video.themoviedb.helper/?info=trakt_recommendations…` | Riga personale vuota (Trakt senza dati): la skin la nasconde. |
