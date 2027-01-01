<img src="plugin.video.s4me.bridge/icon.png" width="110" align="right" alt="Icona di S4Me Ponte">

# Kodi in stile Stremio, con Stream4Me

Trasforma Kodi su Android TV in una home a poster simile a Stremio, **senza torrent**:

- **righe di copertine** per Film, Serie TV e Anime: tendenze, consigliati e "Continua a guardare" da Trakt, novità di StreamingCommunity e AnimeUnity;
- **menu a sinistra**: da qualsiasi riga basta premere ← (o Indietro) per tornarci;
- scegli un film, o un episodio dalla **scheda unica** della serie: una finestra si riempie **man mano** con i siti di [Stream4Me](https://stream4me.github.io/) che lo hanno, già sull'episodio giusto. Scegli sito e lingua e parte il video;
- gli **episodi successivi partono da soli** con la stessa fonte, senza cercare di nuovo, e durante un video si passa al **successivo o al precedente** dal menu del lettore;
- **Cerca** ha la tastiera a sinistra e i risultati a destra, che cambiano a ogni lettera, e ricorda i titoli aperti di recente;
- **Trakt** registra cosa guardi, così "Continua a guardare", "Prossimi episodi" e i consigliati si aggiornano da soli.

Stream4Me non viene modificato: i suoi aggiornamenti continuano ad arrivare normalmente.

| Home | Scelta della fonte |
|---|---|
| ![Home con menu a sinistra](docs/img/home-menu.png) | ![Fonti per JoJo S06E01](docs/img/fonti-anime.png) |
| ![Righe di poster](docs/img/home-strisce.png) | ![Scheda della serie](docs/img/scheda-serie.png) |
| ![Cerca](docs/img/cerca.png) | |

## Come è fatto

| Pezzo | Cosa fa | Da dove arriva |
|---|---|---|
| [Kodi 21 "Omega"](https://kodi.tv/download/android/) | Il media center | Play Store o kodi.tv |
| [Stream4Me](https://github.com/stream4me/addon) (`plugin.video.s4me`) | Cerca e riproduce i contenuti dai siti italiani | Repository S4Me |
| [TMDb Helper](https://github.com/jurialmunkey/plugin.video.themoviedb.helper) 6.x | Catalogo, schede, liste TMDB e Trakt | Repository jurialmunkey |
| [Arctic Zephyr - Reloaded](https://github.com/beatmasterRS/skin.arctic.zephyr.mod) | La skin a righe di poster | Repository ufficiale di Kodi |
| [Skin Shortcuts](https://github.com/mikesilvo164/script.skinshortcuts) | Menu e righe della home | Repository ufficiale di Kodi |
| [Trakt](https://github.com/trakt/script.trakt) | Registra cosa guardi su [trakt.tv](https://trakt.tv) | Repository ufficiale di Kodi |
| **S4Me Ponte** (`plugin.video.s4me.bridge`, questa repo) | Collega TMDb Helper a Stream4Me, finestra delle fonti, scheda della serie, riproduzione, righe pronte, Libreria (videoteca di Stream4Me), **"Configura tutto"** | [Release](https://github.com/Lurpigi/kodi-stile-stremio/releases) di questa repo |

```
Home (Arctic Zephyr - Reloaded), righe pronte di S4Me Ponte
  ├─ film o episodio ─────────────────────────┐
  ├─ serie ──► scheda unica: stagioni, episodi ┤
  │                                            ▼
  │            S4Me Ponte: ricerca parallela sui siti scelti, o la fonte dell'ultima volta
  │                                            │
  └─ novità dei siti ──────────────────────────┴──► video (con le funzioni di Stream4Me)
```

## Installazione

La guida completa, passo per passo da un Kodi appena installato, è in **[docs/installazione.md](docs/installazione.md)**. In breve:

1. installa Kodi 21.3 e attiva *Sorgenti sconosciute*;
2. aggiungi le sorgenti di Stream4Me, di jurialmunkey e del ponte (`https://lurpigi.github.io/kodi-stile-stremio/`);
3. da **Installa da file zip** installa Stream4Me, il repository di jurialmunkey e **S4Me Ponte**, in quest'ordine;
4. apri **S4Me Ponte → Configura tutto**: installa TMDb Helper, skin, Skin Shortcuts e Trakt, poi imposta player, home e skin da solo;
5. collega Trakt (due codici da inserire su trakt.tv/activate).

## Documentazione

- [Installazione su un Kodi pulito](docs/installazione.md)
- [Dispositivi: Android TV, Fire TV, Windows… e cosa comprare](docs/dispositivi.md)
- [Uso quotidiano](docs/uso.md)
- [Come funziona](docs/come-funziona.md)
- [Problemi e soluzioni](docs/problemi.md)
- [Sviluppo e prove con adb](docs/sviluppo.md)
- [Novità per versione](CHANGELOG.md) — il ponte si aggiorna da solo dalle release (vedi [uso](docs/uso.md#aggiornamenti-automatici))
- [Contribuire e segnalare problemi](CONTRIBUTING.md)

## Requisiti provati

- Android TV 9, CPU ARM 32 bit, **1 GB di RAM**, Kodi 21.3: home, ricerca e riproduzione funzionano. Con questa memoria contano gli accorgimenti già inclusi (righe limitate, immagini ridotte).
- Dovrebbe funzionare su qualsiasi Kodi 21 (Android, Fire TV con Fire OS, Windows, Linux), ma è stato provato solo sulla TV qui sopra. Dettagli in [dispositivi](docs/dispositivi.md); le Fire TV nuove con Vega OS **non** possono installare Kodi.
- Kodi 22 "Piers" è ancora in release candidate: non è stato provato.

## Avvertenze

- Questo progetto **non contiene né distribuisce contenuti, link o Stream4Me**. Fornisce solo l'addon ponte e la configurazione.
- Stream4Me si appoggia a siti non ufficiali: l'uso è sotto la tua responsabilità e va valutato secondo le leggi del tuo paese.
- Kodi è un marchio della XBMC Foundation. Questo progetto non è affiliato a Kodi, Stremio, Trakt, TMDB o Stream4Me.

## Licenza

[GPL-3.0-or-later](LICENSE), come Stream4Me.
