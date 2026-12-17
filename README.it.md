# TuxOS

**Il tuo computer. Con Linux.**

TuxOS porta Debian Sid, Plasma 6 e Wayland sui PC AMD64. Condivide Tuxupdate con Tuxphone. L’installazione non richiede un telefono, un account online o servizi cloud.

![Installer TuxOS sul desktop live](docs/screenshots/TuxOS-20261217202918-it.webp)

![Nuovo gestore di accesso Plasma](docs/screenshots/TuxOS-20261217202918-greeter.webp)

[Desktop Plasma installato con Discover](docs/screenshots/TuxOS-20261217202918-desktop.webp) · [Tuxupdate](docs/screenshots/TuxOS-20261217202918-tuxupdate.webp) · [Screenshot QEMU originali della build 27 (20261217202918)](https://github.com/LiohMoeller/TuxOS/actions/runs/50150181095)

> Progetto in sviluppo. Non è disponibile una ISO approvata. I [risultati dei test](https://github.com/LiohMoeller/TuxOS/actions) sono temporanei. Il programma di installazione accetta solo il disco di prova dedicato in QEMU.

## Installazione

La macchina virtuale di riferimento usa UEFI, due core, 6 GiB di RAM e un disco vuoto da 64 GiB. Lo spazio minimo varia con l’immagine. Segui la [guida](docs/build.md) per confrontare l’impronta del certificato con una fonte indipendente, verificare la firma di SHA256SUMS e controllare i file. Il certificato allegato da solo non prova l’origine.

Avvia la ISO come disco ottico virtuale. Per una futura ISO ibrida approvata scrivi l’intera immagine su una chiavetta vuota con KDE ISO Image Writer. Verifica modello e capacità. Tutti i dati saranno cancellati.

La sessione live perde le modifiche allo spegnimento. Apri **Installa TuxOS**, scegli la lingua, prova la tastiera e controlla area e fuso orario. Sono previste anche le varianti svizzere. Scegli un disco vuoto, crea l’account e controlla le partizioni. Confermando autorizzi la cancellazione dell’intero disco. Il dual boot non è disponibile. Rimuovi il supporto al riavvio dopo l’installazione riuscita.

## Applicazioni e protezione

Dolphin, Konsole, Kate, Discover e Firefox di Sid sono inclusi. Flathub viene configurato per ciascun utente da dati locali. Le applicazioni richiedono Internet per il download. Verifica con `flatpak remotes --user`. La rimozione volontaria della fonte viene rispettata dopo la prima configurazione.

Il primo utente dispone di sudo. systemd-homed gestisce una cartella personale LUKS2 per utente. Usa `homectl passwd` per la password e `sudo homectl create NOME --storage=luks --fs-type=ext4` per un altro account dopo aver verificato lo spazio. La gestione utenti di Plasma richiede altri test. Bloccare lo schermo può lasciare la cartella aperta. Termina la sessione e verifica con `homectl inspect NOME`. Conserva una copia cifrata dei dati. Senza un metodo di recupero la perdita della password può essere definitiva.

## Aggiornamenti e ripristino

Usa Tuxupdate per il sistema ed evita aggiornamenti apt. Due slot ospitano /usr e i dati di verifica. Il kernel firmato seleziona la versione. Dopo un aggiornamento la voce precedente di systemd-boot dovrebbe ripristinare il sistema senza ripristinare file personali e configurazioni persistenti. Il canale pubblico e il ripristino automatico attendono la convalida.

Intel, AMD, Mesa, driver NVIDIA liberi, Wi-Fi, audio e stampa richiedono prove reali. I moduli NVIDIA proprietari sono esclusi. Le chiavi Secure Boot di fabbrica non riconoscono il certificato di prova. Vedi [sicurezza](docs/security.md) per i dati fuori dalla home, [architettura](docs/architecture.md) e [compilazione e test del lunedì](docs/build.md).

Codice originale sotto [GPL-3.0-or-later](LICENSE). Restano valide le licenze di terzi. [Crediti](branding/CREDITS) per NASA, VibeOS e Tux di Larry Ewing.
