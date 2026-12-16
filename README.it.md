# TuxOS

**Il tuo computer. Con Linux.**

[Deutsch](README.md) · [English](README.en.md) · [Français](README.fr.md) · [Italiano](README.it.md) · [Español](README.es.md) · [Nederlands](README.nl.md) · [Português](README.pt-BR.md) · [日本語](README.ja.md)

TuxOS è un sistema operativo Linux moderno per PC e portatili AMD64. Unisce l’attualità di Debian Sid a KDE Plasma 6 e Wayland. L’integrità del sistema di base in sola lettura è verificata da dm-verity. Installa le app Flatpak con Discover; Tuxupdate gestisce gli aggiornamenti del sistema. TuxOS è la controparte desktop di Tuxphone e ne condivide le basi tecniche. Non occorrono telefono, account online o servizi cloud.

> **Stato dello sviluppo:** Alpha tecnica: avvio live, installazione, riavvio, accesso, Discover, aggiornamento e ritorno alla versione precedente sono stati verificati in QEMU. Nessuna ISO è ancora approvata. L’installer accetta solo il disco di prova dedicato; il canale di produzione e l’hardware reale non sono convalidati. Non usare queste immagini su un computer di lavoro. [Risultati dei test](https://github.com/LiohMoeller/TuxOS/actions/runs/49836977307) · [Codice sorgente](https://github.com/LiohMoeller/TuxOS)

[Sito del progetto](https://liohmoeller.github.io/TuxOS/it/) · [Risultati dei test / QEMU](docs/validation.md)

## Schermate reali di QEMU

![Installer precedente · Benvenuto](docs/screenshots/TuxOS-20261216134600-it.png)

*Le schermate documentano una fase precedente, non il nuovo installer.*

[Installer precedente · Installazione completata](docs/screenshots/TuxOS-20261216140152-installed.png) · [Accesso Plasma dopo l’avvio dal disco SSD virtuale](docs/screenshots/TuxOS-20261216144024-greeter.png)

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

## Progetti correlati

[Tuxphone](https://github.com/LiohMoeller/Tuxphone) · [Tuxupdate](https://github.com/LiohMoeller/Tuxupdate) · [Contribuisci](https://github.com/LiohMoeller/TuxOS/issues)
