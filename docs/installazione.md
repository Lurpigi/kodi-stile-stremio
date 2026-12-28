# Installazione su un Kodi pulito

Tempo: circa 20 minuti. Ti servono:
- la TV (o box) Android con telecomando e connessione a internet;
- un telefono o un PC per inserire i codici di Trakt;
- un account gratuito su [trakt.tv](https://trakt.tv/auth/join) (facoltativo, ma senza Trakt non ci sono "Continua a guardare" e consigliati).

I nomi dei menu sono indicati in italiano, con l'inglese tra parentesi: Kodi parte in inglese finché non cambi lingua (passo 2).

---

## 1. Installa Kodi 21.3 "Omega"

Usa la **versione stabile più recente**: oggi è la 21.3. Kodi 22 "Piers" è ancora in prova e non è supportato.

**Dal Play Store** (consigliato): cerca *Kodi* (editore *XBMC Foundation*) e installa.

**Dal sito**: se il Play Store non lo offre sulla tua TV, scarica l'APK da [kodi.tv/download/android](https://kodi.tv/download/android/) o dal [mirror ufficiale](https://mirrors.kodi.tv/releases/android/):
- `arm/kodi-21.3-Omega-armeabi-v7a.apk` per le TV a 32 bit (la maggior parte delle TV con 1–2 GB di RAM);
- `arm64-v8a/kodi-21.3-Omega-arm64-v8a.apk` per le TV a 64 bit.

Nel dubbio prova prima l'arm64: se la TV risponde "app non installata", usa l'armeabi-v7a. Per installare un APK sulla TV puoi usare l'app *Downloader* oppure una chiavetta USB e un file manager.

**Fire TV o Windows?** Vedi [dispositivi.md](dispositivi.md) per come installare Kodi; dal passo 2 in poi è tutto uguale.

Hai già Kodi 21.2 o precedente? Installa la 21.3 sopra la vecchia: le impostazioni restano.

Al primo avvio Kodi chiede il permesso di accedere ai file: concedilo.

## 2. Lingua italiana (facoltativo)

**Settings › Interface › Regional › Language** → *Italian*. Kodi scarica la lingua e riavvia l'interfaccia.

## 3. Attiva le sorgenti sconosciute

**Impostazioni › Sistema › Add-on › Sorgenti sconosciute** (*Settings › System › Add-ons › Unknown sources*) → attiva e conferma con **Sì**.

Serve per installare gli zip di Stream4Me, di jurialmunkey e del ponte.

## 4. Aggiungi le sorgenti dei repository

**Impostazioni › Gestione file › Aggiungi sorgente** (*Settings › File manager › Add source*): seleziona `<Nessuno>` (`<None>`), scrivi l'indirizzo, poi il nome, e conferma con **OK**. Fallo tre volte:

| Indirizzo | Nome |
|---|---|
| `https://stream4me.github.io/repo/` | `S4Me repo` |
| `https://jurialmunkey.github.io/repository.jurialmunkey/` | `jurialmunkey` |
| `https://lurpigi.github.io/kodi-stile-stremio/` | `S4Me Ponte` |

Gli indirizzi vanno scritti esattamente così, con la `/` finale.

## 5. Installa Stream4Me

**Add-on › Installa da file zip** (*Add-ons › Install from zip file*; nel menu Add-on è l'icona della scatola aperta in alto) → **S4Me repo** → **S4Me-installer.zip**.

L'installer scarica Stream4Me: segui le sue domande. Alla fine in **Add-on › Add-on video** compare *Stream4Me*. Aprilo una volta e accetta le condizioni iniziali.

Riferimento: istruzioni ufficiali su [stream4me.github.io](https://stream4me.github.io/).

## 6. Installa il repository di jurialmunkey

**Add-on › Installa da file zip** → **jurialmunkey** → **repository.jurialmunkey-x.y.zip** (la versione può cambiare; oggi è la 3.7).

Da questo repository arriva **TMDb Helper 6**. Quello nel repository ufficiale di Kodi è più vecchio e non va bene.

## 7. Installa S4Me Ponte

**Add-on › Installa da file zip** → **S4Me Ponte** → **plugin.video.s4me.bridge-x.y.z.zip** (c'è sempre l'ultima versione).

Kodi conferma con la notifica *S4Me Ponte – Add-on installato*. Se dice che manca una dipendenza, Stream4Me (passo 5) non è installato.

Le versioni successive arrivano da sole (vedi [uso.md](uso.md#aggiornamenti-automatici)): questo passo si fa solo la prima volta.

**Se la sorgente non si apre**, si può portare lo zip sulla TV a mano:
1. Dalla pagina [Releases](https://github.com/Lurpigi/kodi-stile-stremio/releases) di questa repo scarica `plugin.video.s4me.bridge-<versione>.zip` (dal telefono o dal PC).
2. Copialo sulla TV con una chiavetta USB, con un'app per inviare file (es. *Send Files to TV*: finisce in *Download*) o con adb (vedi [sviluppo.md](sviluppo.md)): `adb push plugin.video.s4me.bridge-<versione>.zip /sdcard/Download/`.
3. **Add-on › Installa da file zip** → sfoglia fino allo zip (chiavetta USB, oppure *Root filesystem › sdcard › Download*) → selezionalo.

## 8. "Configura tutto"

**Add-on › Add-on video › S4Me Ponte › Configura tutto**.

![Configura tutto](img/configura-tutto.png)

Rispondi **Sì**. Il ponte:
1. installa dai repository **TMDb Helper**, la skin **Arctic Zephyr - Reloaded**, **Skin Shortcuts** e **Trakt**. Per ognuno Kodi chiede *"Vuoi installare…?"*: rispondi **Sì**. Possono servire un paio di minuti;
2. copia il player **Stream4Me** in TMDb Helper e lo rende predefinito per film ed episodi;
3. imposta TMDb Helper in italiano e con immagini di qualità media (più leggere);
4. scrive la home: menu **Film, Serie TV, Anime, Cerca, Stream4Me, Impostazioni, Spegni** con le loro righe;
5. attiva la skin con il menu a sinistra. Kodi chiede *"Mantenere questa skin?"* e il ponte risponde da solo;
6. scrive `advancedsettings.xml` (immagini in cache più piccole), se non ne hai già uno;
7. chiede se collegare Trakt adesso.

"Configura tutto" si può rilanciare quando vuoi: per esempio dopo aver aggiornato il ponte, per ripristinare la home originale. La home precedente resta salvata come `.bak` in `userdata/addon_data/script.skinshortcuts/`.

## 9. Collega Trakt

Se al passo 8 hai risposto **Sì**, le due richieste partono da sole; altrimenti: **S4Me Ponte › Collega Trakt**.

Ci sono **due** autorizzazioni, perché sono due addon diversi:

| Finestra | Serve per |
|---|---|
| *Trakt Authentication* di **TMDb Helper** | Righe "Continua a guardare", "Prossimi episodi", "Consigliati", watchlist |
| *Trakt Account Authorization* dell'addon **Trakt** (logo rosso, con QR) | Registrare su Trakt cosa guardi (*scrobbling*) |

Per ognuna: apri [trakt.tv/activate](https://trakt.tv/activate) dal telefono (o scansiona il QR), accedi, inserisci il codice mostrato sulla TV e conferma. La finestra si chiude da sola. Se TMDb Helper chiede *"Set Trakt as the default sync provider?"* rispondi **Default**.

Il codice scade dopo qualche minuto: se scade, rilancia **Collega Trakt**.

## 10. Riavvia Kodi

Esci da Kodi (**Spegni › Esci**) e riaprilo: `advancedsettings.xml` viene letto solo all'avvio.

## 11. Impostazioni consigliate di Stream4Me

In **Stream4Me › Impostazioni**:
- I siti in cui cercare li ha già impostati Configura tutto (StreamingCommunity, AnimeUnity e AnimeSaturn); si cambiano da **S4Me Ponte › Siti in cui cercare**. Vedi [uso.md](uso.md#rendere-la-ricerca-più-veloce).
- Se TMDB è lento, non disattivare *Cerca informazioni su TMDB*: alcune righe di Stream4Me ne hanno bisogno.

## 12. Prova

1. **Film** → prima riga → **OK** su un poster: si apre la finestra delle fonti, che si riempie nel giro di qualche secondo. Se la fonte è una sola il video parte da solo.
2. Altrimenti scegli una fonte: parte il video.
3. **Serie TV** → **OK** su una serie: si apre la scheda con stagioni ed episodi → **OK** su un episodio.

Se qualcosa non va: [problemi.md](problemi.md).

---

## Da Kodi già configurato (aggiornamento del ponte)

Dalla 0.5.0 il ponte si aggiorna da solo all'avvio di Kodi (vedi [uso.md](uso.md#aggiornamenti-automatici)). Per aggiornare a mano:

1. Installa il nuovo zip da **Installa da file zip** → **S4Me Ponte** (sovrascrive il vecchio). Se non hai la sorgente, aggiungila come al passo 4.
2. Se la release dice che la home è cambiata, rilancia **S4Me Ponte › Configura tutto**.

## Disinstallare / tornare indietro

- **Skin standard**: **Impostazioni › Interfaccia › Skin** → *Estuary*.
- **Home precedente**: in `userdata/addon_data/script.skinshortcuts/` rinomina i file `.bak` togliendo l'estensione e cancella `skin.arctic.zephyr.mod.hash`.
- **Ponte**: **Add-on › Add-on video › S4Me Ponte** → menu contestuale → **Informazioni › Disinstalla**. In TMDb Helper torna a scegliere il player (o "Chiedi").
