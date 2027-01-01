# Sviluppo e prove con adb

## Struttura della repo

```
plugin.video.s4me.bridge/        l'addon (quello che va nello zip)
  addon.xml                      id, versione, dipendenza da Stream4Me
  main.py                        ingresso: righe pronte con disegna.py, il resto a principale.py
  principale.py                  legge ?mode=… e chiama il modulo giusto
  avvio.py                       dal titolo al video: fonti, scelta, riproduzione, memoria
  fonti.py                       ricerca parallela, riconoscimento titoli/stagioni, episodi
  finestra.py                    finestra delle fonti che si riempie man mano
  riproduci.py                   prepara e avvia il video con le funzioni di Stream4Me
  prossimo.py                    episodio successivo e precedente durante un video
  tasto.py                       il tasto ⏮ del menu del video, nella skin
  qualita.py                     qualità del video (impostazione e scelta)
  serie.py                       scheda unica della serie
  righe.py                       righe della home (ROWS), come si preparano
  disegna.py                     copie delle righe e loro disegno (pochi import: va tenuto leggero)
  cerca.py                       voce Cerca: tastiera, risultati, titoli recenti
  cronologia.py                  titoli aperti di recente
  libreria.py                    Libreria (videoteca di Stream4Me)
  memoria.py                     cosa si ricorda di ogni titolo
  veloce.py                      richieste in meno, solo nel processo del ponte
  tmdb_dati.py                   richieste a TMDB
  comune.py                      log, file di dati, caricamento e chiusura di Stream4Me
  contesto.py, contesto_fonte.py voci del menu contestuale
  home.py                        porta la home di prima della 0.7 alle righe nuove
  setup.py                       "Configura tutto" e "Collega Trakt"
  siti.py                        siti usati dalla ricerca, predefiniti
  aggiorna.py                    aggiornamento dalle release di GitHub (verifica SHA-256)
  service.py                     sempre attivo: righe scadute, Libreria, aggiornamenti
  resources/settings.xml         Impostazioni del ponte
  resources/setup/               file copiati da Configura tutto
    s4me.json                    player di TMDb Helper
    mainmenu.DATA.xml            menu della home  ┐ generati da tools/genera_home.py
    skin.arctic.zephyr.mod.properties  righe     ┘
    advancedsettings.xml         cache immagini ridotta
  resources/skins/Default/       layout di fonti, scheda della serie e Cerca
tools/
  genera_home.py                 menu e righe della home (modifica qui, poi rigenera)
  genera_tastiera.py             tasti della pagina Cerca
  genera_icona.py                icona dell'addon (serve Pillow)
  build_zip.py                   crea dist/plugin.video.s4me.bridge-<versione>.zip e il suo .sha256
  genera_sorgente.py             pagina della sorgente per Kodi (la usa il workflow)
  dev/rpc.py, dev/ls.sh          JSON-RPC verso Kodi, per le prove
docs/                            guide
```

## Ciclo di modifica

1. Modifica i file in `plugin.video.s4me.bridge/` (o la home in `tools/genera_home.py`, poi `python tools/genera_home.py`).
2. Copia i file sulla TV (sotto) e riprova. Le modifiche ai `.py` valgono dalla chiamata successiva, senza riavviare Kodi; per `addon.xml` serve riavviare Kodi.
3. Per una release: aumenta `version` in `addon.xml`, aggiorna `<news>` e [CHANGELOG.md](../CHANGELOG.md), poi `python tools/build_zip.py` e pubblica **lo zip e il suo `.sha256`** (l'aggiornamento automatico rifiuta release senza checksum). Il tag deve essere `v<versione>`:

```
python tools/build_zip.py
gh release create v0.9.0 dist/plugin.video.s4me.bridge-0.9.0.zip dist/plugin.video.s4me.bridge-0.9.0.zip.sha256 --title "S4Me Ponte 0.9.0" --notes-file note.md
```

Alla pubblicazione, `.github/workflows/sorgente.yml` mette lo zip dell'ultima release sulla sorgente per Kodi, <https://lurpigi.github.io/kodi-stile-stremio/> (GitHub Pages). Non c'è niente da fare a mano; per rifarla: `gh workflow run sorgente.yml`.

## adb sulla TV

Sulla TV: **Impostazioni › Preferenze dispositivo › Info** → premi 7 volte *Build* per attivare le opzioni sviluppatore, poi **Opzioni sviluppatore › Debug USB / Debug ADB in rete**. Annota l'indirizzo IP della TV (*Rete › stato*).

Dal PC (su Windows funziona anche adb dentro WSL):

```
adb connect <IP-della-TV>:5555          # la prima volta la TV chiede di autorizzare il PC
adb devices
```

Percorsi utili (Kodi per Android):

```
K=/sdcard/Android/data/org.xbmc.kodi/files/.kodi
$K/addons/plugin.video.s4me.bridge/     l'addon installato
$K/userdata/addon_data/                 impostazioni degli addon
$K/temp/kodi.log                        log
```

Copiare il ponte sulla TV:

```
adb push plugin.video.s4me.bridge/*.py plugin.video.s4me.bridge/addon.xml plugin.video.s4me.bridge/resources \
         /sdcard/Android/data/org.xbmc.kodi/files/.kodi/addons/plugin.video.s4me.bridge/
```

Leggere il log del ponte:

```
adb shell cat /sdcard/Android/data/org.xbmc.kodi/files/.kodi/temp/kodi.log | grep 's4me.bridge'
```

Riavviare Kodi (evita il tasto HOME di Android, `keyevent 3`: sulle TV con poca RAM il sistema può chiudere Kodi):

```
adb shell am force-stop org.xbmc.kodi
adb shell monkey -p org.xbmc.kodi -c android.intent.category.LAUNCHER 1
```

Telecomando da adb: `adb shell input keyevent 19|20|21|22` (su/giù/sinistra/destra), `23` (OK), `4` (Indietro). Screenshot: `adb exec-out screencap -p > schermo.png`.

## JSON-RPC

Kodi accetta JSON-RPC sulla porta TCP 9090 dalle app sulla stessa TV (*Consenti il controllo remoto dalle applicazioni su questo sistema*, attivo di default). Con adb la porta si inoltra al PC:

```
adb forward tcp:9090 tcp:9090
python3 tools/dev/rpc.py JSONRPC.Version
python3 tools/dev/rpc.py Player.Open '{"item":{"file":"plugin://plugin.video.themoviedb.helper/?info=play&tmdb_type=movie&tmdb_id=27205"}}'
tools/dev/ls.sh "plugin://plugin.video.themoviedb.helper/?info=trakt_trending&tmdb_type=movie"
adb forward --remove-all                # a fine prove
```

Tre cose da sapere nelle prove:
- **Trakt.** Un video di prova finisce nella cronologia vera: portarlo oltre l'80% lo segna come visto. Durante le prove imposta sull'elemento la proprietà `script.trakt.exclude` (in `riproduci.deliver`, dopo `setPath`), e toglila alla fine.
- **Finestre.** `Files.GetDirectory` su un indirizzo che apre una finestra (scheda, fonti) blocca JSON-RPC, e `Addons.ExecuteAddon` apre l'indirizzo come cartella, che Kodi ricarica a fine video. Meglio arrivarci dalla home con `Input.*`, o usare la modalità debug qui sotto.
- **Arresti di Kodi.** Non lasciano traccia in `kodi.log`: la causa è in `adb logcat -d -b crash`.

## Modalità debug della ricerca

Aggiungendo `&debug=1` a un URL di film o episodio, la ricerca gira senza finestra e scrive tempi e fonti nel log:

```
tools/dev/ls.sh "plugin://plugin.video.s4me.bridge/?type=episode&tmdb=45790&season=5&episode=15&debug=1" 250
adb shell cat .../temp/kodi.log | grep 's4me.bridge\] DEBUG'
```

```
[s4me.bridge] DEBUG +7.4s animesaturn | ITA | Ep. 3 · Stone Ocean Parte 2 | 3
[s4me.bridge] DEBUG +11.6s toonitalia | ITA | Ep. 15 · Stone Ocean | 15 - Unità di massima sicurezza
[s4me.bridge] DEBUG finished=True after 19.3s, 7 sources
```

Casi di prova usati:

| Caso | URL (parametri) | Atteso |
|---|---|---|
| Film | `type=movie&tmdb=27205` (Inception) | StreamingCommunity in < 5 s |
| Serie con stagioni sul sito | `type=episode&tmdb=1396&season=2&episode=5` (Breaking Bad) | tutte su 2x05 |
| Anime con titolo diverso in italiano | `type=episode&tmdb=204635&season=1&episode=5` (Orb) | AnimeUnity e AnimeSaturn, Ep. 5 |
| Anime, stagione con nome | `type=episode&tmdb=45790&season=6&episode=1` (JoJo, Steel Ball Run) | Ep. 1 di Steel Ball Run, ITA e Sub-ITA |
| Anime diviso in parti | `type=episode&tmdb=45790&season=5&episode=15` | Parte 2 · Ep. 3, oppure "scegli l'episodio" |
| Anime lungo | `type=episode&tmdb=37854&season=1&episode=10` (One Piece) | Ep. 10, nessun remake 2023 |

## Aggiungere una riga di Stream4Me

1. Elenca il menu del canale: `tools/dev/ls.sh "plugin://plugin.video.s4me/?channel=streamingcommunity&action=mainlist"`.
2. Il campo `file` della voce (es. *Aggiunti di recente*) è un elemento di Stream4Me in base64: servono `channel`, `action`, `args` e la parte finale di `url`.
3. Aggiungi la riga a `ROWS` in `righe.py` con `_s4me(...)`, usala in `tools/genera_home.py` con `riga('nome')`, rigenera e rilancia Configura tutto.

## Ripristinare la TV di prova

Prima di cambiare Kodi conviene salvare `userdata` (esclusa la cache delle miniature):

```
adb shell "cd /sdcard/Android/data/org.xbmc.kodi/files/.kodi && tar -czf /sdcard/kodi-userdata.tgz --exclude=userdata/Thumbnails userdata"
adb pull /sdcard/kodi-userdata.tgz
```

Il backup contiene i token di Trakt: **non** metterlo nella repo (`backup-tv/` è in `.gitignore`).
