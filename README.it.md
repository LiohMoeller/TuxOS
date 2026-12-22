# TuxOS

**Il tuo computer. Con Linux.**

[Deutsch](README.md) · [English](README.en.md) · [Français](README.fr.md) · Italiano · [Español](README.es.md) · [Nederlands](README.nl.md) · [Português (Brasil)](README.pt-BR.md) · [日本語](README.ja.md)

Con TuxOS desideriamo portare la libertà di Linux sul tuo computer. Uniamo **KDE Plasma** a una base Debian Sid immutabile, offrendoti un desktop che funziona su Wayland e che puoi personalizzare a tuo piacimento. Discover ti permette di installare altre app come Flatpak nel tuo account, mentre LUKS2 protegge la tua cartella personale con la cifratura.

Forse conosci già [Tuxphone](https://tuxphone.spacefun.ch/), il nostro sistema Linux per smartphone. TuxOS ne è la controparte desktop e condivide con esso le basi tecniche e l’applicazione Tuxupdate. Puoi utilizzarlo in autonomia, senza smartphone, account online o servizi cloud.

## Scarica TuxOS

| Piattaforma | Stato |
| --- | --- |
| PC Intel e AMD (64 bit, UEFI) | Release |

Se usi una versione con UKI, salva i tuoi dati prima di reinstallare TuxOS. Se il firmware riconosce lo shim di Debian, puoi usare Secure Boot senza registrare una chiave TuxOS. La firma del kernel non copre né l’initramfs separato né i parametri di avvio.

**UEFI necessario:** TuxOS si avvia esclusivamente in modalità UEFI. L’avvio con BIOS tradizionale (Legacy Boot) non è supportato. Attiva UEFI anche nelle macchine virtuali, ad esempio tramite OVMF in QEMU/KVM.

**[Scarica la ISO · Somme di controllo](https://github.com/LiohMoeller/TuxOS/releases/latest)** · [Tutte le versioni](https://github.com/LiohMoeller/TuxOS/releases)

> [!WARNING]
> L’installazione cancella tutto il disco selezionato. Usa un disco virtuale vuoto. Abbiamo provato l’installazione in QEMU con VirtIO, SATA e NVMe.

## Installa TuxOS con il programma grafico

Quando vuoi installare TuxOS, apri **Installa TuxOS** dal desktop live. Il programma grafico ti accompagnerà passo dopo passo.

### 1. Scegli la lingua

Scegli la lingua che preferisci. La schermata di benvenuto ti presenta TuxOS e ti guida nei passaggi successivi.

![Scegli la lingua](docs/screenshots/installer-current/installer-it.png)

### 2. Configura la tastiera

Scegli il layout della tastiera fisica e prova lettere, numeri e caratteri speciali nel campo di testo.

![Configura la tastiera](docs/screenshots/installer-current/keyboard.png)

### 3. Imposta area e ora

Seleziona la regione e il fuso orario per visualizzare correttamente date, numeri e ora.

![Imposta area e ora](docs/screenshots/installer-current/region.png)

### 4. Scegli il disco di destinazione

Seleziona il disco su cui vuoi installare TuxOS. Verifica il nome e la capacità per assicurarti di aver scelto il disco giusto. **L’installazione cancella tutti i dati del disco selezionato.**

![Scegli il disco di destinazione](docs/screenshots/installer-current/drive.png)

### 5. Crea il tuo account

Inserisci il tuo nome, il nome utente e un nome per il computer. Scegli una password lunga e unica, che userai per accedere e sbloccare la cartella personale cifrata con LUKS2.

![Crea il tuo account](docs/screenshots/installer-current/account.png)

### 6. Controlla le impostazioni

Prenditi un momento per leggere il riepilogo, prestando particolare attenzione al disco. Conferma esplicitamente che il disco può essere cancellato completamente prima di avviare l’installazione.

![Controlla le impostazioni](docs/screenshots/installer-current/review.png)

### 7. Installa TuxOS

L’installer verifica le firme e configura il sistema. Lascia acceso il computer e non rimuovere ancora il supporto di installazione.

![Installa TuxOS](docs/screenshots/installer-current/installation.png)

### 8. Riavvia

Una volta completata l’installazione con successo, riavvia il computer e rimuovi il supporto di installazione. Potrai accedere con il tuo nuovo account.

![Riavvia](docs/screenshots/installer-current/complete.png)

## Primo avvio

Dopo il riavvio accedi con il tuo nuovo account tramite Plasma Login Manager: il desktop KDE Plasma ti darà il benvenuto.

![Accesso a Plasma](docs/screenshots/desktop-current/greeter-1.png)

Conserva la password in un luogo sicuro, perché senza di essa potresti perdere l’accesso ai tuoi file. Ti consigliamo quindi di conservare copie di sicurezza cifrate e separate dei file importanti.

## Installa applicazioni

TuxOS include già diverse applicazioni, tra cui Firefox, Dolphin, Konsole, Kate, Ark, Spectacle, Gwenview e Okular. Se ne desideri altre, con **Discover** puoi installare e aggiornare i Flatpak da Flathub, configurato per il tuo account. Se l’elenco è vuoto, verifica la connessione Internet e riapri Discover. Puoi anche usare `flatpak remotes --user` per consultare le tue fonti personali.

![Discover sul desktop Plasma installato](docs/screenshots/desktop-current/plasma-discover.png)

## Come ricevo gli aggiornamenti?

Per mantenere aggiornato il computer, **Tuxupdate** si occupa del sistema mentre Discover gestisce le app. A differenza di una normale installazione Debian, TuxOS aggiorna l’intera base immutabile anziché i singoli pacchetti di sistema tramite apt. Due slot di sistema ti consentono, se necessario, di tornare alla versione precedente disponibile, senza ripristinare i file o le impostazioni personali.

![Tuxupdate – aggiornamento di sistema](docs/screenshots/desktop-current/tuxupdate.png)

Il [workflow](https://github.com/LiohMoeller/TuxOS/actions/workflows/preview.yml) crea immagini per modifiche rilevanti, manualmente e ogni lunedì.

## Aiuto e licenze

Ci fa piacere conoscere la tua esperienza con TuxOS. Se qualcosa non funziona come previsto, puoi [segnalare un problema](https://github.com/LiohMoeller/TuxOS/issues) indicando la versione dell’immagine e il messaggio di errore. Ricordati di rimuovere i dati personali dai log prima di condividerli.

[Architettura](docs/architecture.md) · [Sicurezza](docs/security.md) · [Test](docs/validation.md)

Codice originale sotto [GPL-3.0-or-later](LICENSE). Vedi i [crediti](branding/CREDITS) per immagini e icone.

Progetti correlati: [Tuxphone](https://tuxphone.spacefun.ch/) · [Tuxupdate](https://github.com/LiohMoeller/Tuxupdate)

## Per sviluppatori e tester: prova TuxOS in QEMU

[Build e test](https://github.com/LiohMoeller/TuxOS/actions)

[Tutte le versioni · ISO · Somme di controllo](https://github.com/LiohMoeller/TuxOS/releases)

La VM di riferimento usa UEFI, due core CPU, 6 GiB di RAM e un SSD virtuale vuoto da 64 GiB. La dimensione minima dipende dall’immagine. Segui la [guida alla compilazione](docs/build.md) per creare un’immagine di prova e verificare firme e checksum SHA-256. Un certificato di prova incluso non basta a stabilirne l’autenticità.

Avvia la VM con la ISO come unità ottica e scegli **TuxOS Live**. Le modifiche alla sessione live si perdono allo spegnimento.
