# TuxOS

**Il tuo computer. Con Linux.**

[Deutsch](README.md) · [English](README.en.md) · [Français](README.fr.md) · Italiano · [Español](README.es.md) · [Nederlands](README.nl.md) · [Português (Brasil)](README.pt-BR.md) · [日本語](README.ja.md)

TuxOS combina **KDE Plasma** con una base Debian Sid immutabile. Il desktop usa Wayland e si può personalizzare come di consueto. Installa altre app come Flatpak nel tuo account tramite Discover. La tua cartella personale è cifrata con LUKS2.

TuxOS è la controparte desktop di Tuxphone. I due progetti condividono basi tecniche e Tuxupdate. Non occorrono smartphone, account online o servizi cloud.

## Computer e immagini

| Piattaforma | Stato |
| --- | --- |
| PC Intel e AMD (64 bit, UEFI) | In sviluppo |
| QEMU (AMD64, UEFI) | Testato in VM |

> [!WARNING]
> TuxOS è in una fase iniziale di sviluppo. Non esiste ancora una ISO approvata. Il programma di installazione accetta solo il disco virtuale di prova dedicato. **L’installazione cancella tutto il disco di destinazione.** Non usare ancora un computer di lavoro.

[Build e test](https://github.com/LiohMoeller/TuxOS/actions) · [Schermate QEMU della build 32](https://github.com/LiohMoeller/TuxOS/actions/runs/50163060542)

**ISO di prova per QEMU (AMD64):** [Build CI attuali](https://github.com/LiohMoeller/TuxOS/actions/workflows/preview.yml) · [Build 35 testata](https://github.com/LiohMoeller/TuxOS/actions/runs/50261124669). Scegli un’esecuzione riuscita degli ultimi due giorni e scarica `unqualified-ci-media` in «Artifacts» (accesso a GitHub richiesto). L’archivio contiene la ISO e i file di verifica. Gli artefatti scadono dopo due giorni. Solo per VM QEMU di prova isolate; ISO non approvata.

## Prova TuxOS in QEMU

La VM di riferimento usa UEFI, due core CPU, 6 GiB di RAM e un SSD virtuale vuoto da 64 GiB. La dimensione minima dipende dall’immagine. Segui la [guida alla compilazione](docs/build.md) per creare un’immagine di prova e verificare firme e checksum SHA-256. Un certificato di prova incluso non basta a stabilirne l’autenticità.

Avvia la VM con la ISO come unità ottica e scegli l’opzione per provare o installare TuxOS. Le modifiche alla sessione live si perdono allo spegnimento.

## Installa TuxOS con il programma grafico

Apri **Installa TuxOS** sul desktop live.

### 1. Scegli la lingua

La schermata iniziale presenta TuxOS e ti guida nell’installazione.

![Schermata iniziale dell’installer TuxOS (build 32)](docs/screenshots/TuxOS-20261217213544-it.webp)

### 2. Configura tastiera e regione

Seleziona il layout della tastiera e prova i caratteri speciali. Scegli poi regione e fuso orario.

### 3. Scegli il disco e crea un account

Seleziona l’SSD virtuale vuoto, crea il tuo account, assegna un nome al computer e scegli una password lunga e unica. La password apre anche la tua cartella personale cifrata.

### 4. Conferma l’installazione

Controlla il riepilogo e il disco di destinazione. L’installazione inizia solo dopo la tua conferma esplicita. Lascia acceso il computer e rimuovi la ISO al riavvio dopo il completamento.

## Primo avvio

Accedi con il nuovo account tramite Plasma Login Manager. Si apre KDE Plasma.

![Accesso a Plasma (build 32)](docs/screenshots/TuxOS-20261217213544-greeter.webp)

Custodisci la password. Senza di essa o un metodo di recupero predisposto potresti perdere l’accesso ai tuoi dati. Conserva copie di sicurezza cifrate separate.

## Installa applicazioni

TuxOS include Firefox, Dolphin, Konsole, Kate, Ark, Spectacle, Gwenview e Okular. Con **Discover** installi e aggiorni i Flatpak da Flathub, configurato per il tuo account. Se l’elenco è vuoto, verifica Internet e riapri Discover. Il comando `flatpak remotes --user` mostra le fonti personali.

![Discover sul desktop Plasma installato (build 27)](docs/screenshots/TuxOS-20261217202918-desktop.webp)

## Come ricevo gli aggiornamenti?

Usa **Tuxupdate** per il sistema e Discover per le app. La base immutabile viene aggiornata interamente, non con singoli pacchetti apt. Due slot di sistema permettono di tornare alla versione precedente disponibile; i file e le impostazioni personali non vengono ripristinati.

![Tuxupdate alpha8 – aggiornamento di sistema (build 32)](docs/screenshots/TuxOS-20261217213544-tuxupdate.webp)

Il [workflow](https://github.com/LiohMoeller/TuxOS/actions/workflows/preview.yml) crea immagini per modifiche rilevanti, manualmente e ogni lunedì. Il canale pubblico non è ancora approvato.

## Aiuto e licenze

[Segnala un problema](https://github.com/LiohMoeller/TuxOS/issues) con versione dell’immagine e messaggio di errore, rimuovendo i dati personali dai log.

[Architettura](docs/architecture.md) · [Sicurezza](docs/security.md) · [Test](docs/validation.md)

Codice originale sotto [GPL-3.0-or-later](LICENSE). Vedi i [crediti](branding/CREDITS) per immagini e icone.

Progetti correlati: [Tuxphone](https://github.com/LiohMoeller/Tuxphone) · [Tuxupdate](https://github.com/LiohMoeller/Tuxupdate)
