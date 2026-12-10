# Dispositivi

Il ponte è un add-on Python di Kodi: gira ovunque giri **Kodi 21** con Stream4Me e TMDb Helper. Cambia solo il modo di installare Kodi.

| Dispositivo | Funziona? | Note |
|---|---|---|
| **Android TV / Google TV** (TV, box, chiavette) | Sì, **provato** | Kodi dal Play Store. È la scelta consigliata. |
| **Fire TV con Fire OS** (Fire TV Stick fino al 2024, Fire TV Cube, molte TV "Fire TV Edition") | Sì in teoria, non provato | Kodi non è nell'Appstore di Amazon: si installa l'APK con *Downloader*. Vedi sotto. |
| **Fire TV con Vega OS** (Fire TV Stick 4K Select, Fire TV Stick HD 2026 e i modelli nuovi) | **No** | Vega OS non è Android: niente Kodi, niente APK, niente adb. |
| **Windows** | Sì, non provato | Kodi da [kodi.tv/download/windows](https://kodi.tv/download/windows/) o dal Microsoft Store. Stessi passi della guida, saltando l'APK. |
| **Linux, macOS** | Sì in teoria, non provato | Kodi dal sito o dal gestore pacchetti. |
| **iPhone, iPad, Apple TV** | Sconsigliato | Kodi non è sull'App Store: va firmato e reinstallato periodicamente. |

## Fire TV

Fire OS è una versione di Android modificata da Amazon, quindi Kodi e il ponte funzionano come su Android TV. Tre cose da sapere:

1. **Controlla il sistema operativo prima di comprare.** Amazon sta passando i nuovi modelli a **Vega OS**, che non è Android e non permette di installare app esterne. Su un dispositivo già in casa: **Impostazioni › La mia Fire TV › Informazioni**; se compare *Fire OS 7* o *Fire OS 8* va bene.
2. **Installazione di Kodi**: dall'Appstore installa *Downloader*, attiva **Impostazioni › La mia Fire TV › Opzioni sviluppatore › Installa app sconosciute** per Downloader e scarica l'APK da [kodi.tv/download/android](https://kodi.tv/download/android/). Se *Opzioni sviluppatore* non c'è: **La mia Fire TV › Informazioni**, premi OK sette volte sul nome del dispositivo.
3. **Il futuro è incerto**: Amazon ha già iniziato a limitare alcune app installate fuori dall'Appstore. Kodi oggi funziona, ma una Fire TV comprata adesso potrebbe non permetterlo tra un anno.

**adb** su Fire OS funziona come su Android TV: **Opzioni sviluppatore › Debug ADB** attivo, poi `adb connect <ip>:5555` (la TV chiede di autorizzare il PC la prima volta). Le prove descritte in [sviluppo.md](sviluppo.md) valgono uguali.

## Se devi comprare una TV o un box

- **Google TV / Android TV** è la scelta più sicura: Kodi dal Play Store, aggiornamenti automatici, adb disponibile. Vanno bene le TV Sony, Philips, TCL, Hisense con Google TV, oppure un box/chiavetta Google TV da collegare a qualsiasi TV.
- **Almeno 2 GB di RAM**, meglio 3 o più. Con 1 GB funziona, ma solo grazie alle righe limitate e alle immagini ridotte; con più memoria la home è più veloce e si possono aggiungere righe.
- **CPU a 64 bit** (arm64): con Kodi 22 e successivi le versioni a 32 bit potrebbero non essere più seguite.
- **Spazio libero**: almeno 2 GB per Kodi, add-on e immagini in cache.
- Evita le TV con sistemi propri (Tizen di Samsung, webOS di LG, Vega OS di Amazon): non hanno Kodi.
