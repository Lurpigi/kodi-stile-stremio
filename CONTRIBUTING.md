# Contribuire

Grazie dell'interesse. Il progetto è piccolo: poche regole, ma importanti.

## Regole del progetto

- **Stream4Me non si modifica.** Il ponte lo usa così com'è, in modo che i suoi aggiornamenti continuino a funzionare. Se serve un cambiamento dentro Stream4Me, va proposto a [Stream4Me](https://github.com/stream4me/addon).
- **Niente torrent.** I canali torrent restano esclusi dalla ricerca.
- **Niente link a contenuti.** Né nel codice, né nelle segnalazioni, né negli screenshot.
- **Leggero per TV con 1 GB di RAM.** Al massimo 5 righe per voce di menu, immagini ridotte. Una modifica che pesa di più va provata su un dispositivo con poca memoria.
- **Testi in italiano**, sia nell'addon sia nelle guide.

## Segnalazioni

Usa i modelli in [Issues › New issue](https://github.com/Lurpigi/kodi-stile-stremio/issues/new/choose):
- **Qualcosa non funziona**: errori, blocchi, home vuota.
- **Titolo o episodio non trovato**: la finestra delle fonti non trova qualcosa che su Stream4Me c'è.
- **Proposta**: idee.

Prima di incollare un log togli token di Trakt, password, IP e nomi utente.

## Modifiche al codice

1. Leggi [docs/come-funziona.md](docs/come-funziona.md) e [docs/sviluppo.md](docs/sviluppo.md): spiegano i file del ponte, come provarlo con adb e JSON-RPC e come creare lo zip.
2. Lavora su un branch, una modifica per pull request.
3. Se cambia l'addon: alza la versione in `plugin.video.s4me.bridge/addon.xml` e aggiungi una voce in [CHANGELOG.md](CHANGELOG.md).
4. Se cambiano le righe della home: modifica `tools/genera_home.py` e rigenera i file in `plugin.video.s4me.bridge/resources/setup/`, non modificarli a mano.
5. Prova su un Kodi vero (anche Kodi per Windows va bene per la logica; la memoria va provata su una TV o un box).

## Pubblicare una versione

```powershell
python tools/build_zip.py
```

Crea `dist/plugin.video.s4me.bridge-<versione>.zip`. Poi una release su GitHub con tag `v<versione>`, lo zip allegato e le note prese dal CHANGELOG.

## Licenza

Contribuendo accetti che il tuo codice sia distribuito con la licenza [GPL-3.0](LICENSE) del progetto.
