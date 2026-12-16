# TuxOS

**Je computer. Met Linux.**

[Deutsch](README.md) · [English](README.en.md) · [Français](README.fr.md) · [Italiano](README.it.md) · [Español](README.es.md) · [Nederlands](README.nl.md) · [Português](README.pt-BR.md) · [日本語](README.ja.md)

TuxOS is een modern Linux-besturingssysteem voor AMD64-pc’s en laptops. Het combineert de actualiteit van Debian Sid met KDE Plasma 6 en Wayland. dm-verity controleert de integriteit van het alleen-lezen basissysteem. Installeer Flatpak-apps via Discover; Tuxupdate beheert systeemupdates. TuxOS is de desktoptegenhanger van Tuxphone en deelt de technische basis. Een telefoon, online account of clouddienst is niet nodig.

> **Ontwikkelingsstatus:** Technische alfa: live opstarten, installatie, herstart, aanmelden, Discover, update en terugkeer naar de vorige versie zijn succesvol getest in QEMU. Er is nog geen goedgekeurde ISO. Het installatieprogramma accepteert alleen de speciale testschijf; het productiekanaal en fysieke hardware zijn niet gevalideerd. Gebruik deze images niet op een werkcomputer. [Testresultaten](https://github.com/LiohMoeller/TuxOS/actions/runs/49836977307) · [Broncode](https://github.com/LiohMoeller/TuxOS)

[Projectwebsite](https://liohmoeller.github.io/TuxOS/nl/) · [Testresultaten / QEMU](docs/validation.md)

## Echte QEMU-schermafbeeldingen

![Eerder installatieprogramma · Welkom](docs/screenshots/TuxOS-20261216134600-nl.png)

*De afbeeldingen tonen een eerdere ontwikkelingsfase, niet het vernieuwde installatieprogramma.*

[Eerder installatieprogramma · Installatie voltooid](docs/screenshots/TuxOS-20261216140152-installed.png) · [Plasma-aanmelding na starten vanaf de virtuele SSD](docs/screenshots/TuxOS-20261216144024-greeter.png)

## Installatie

De referentie-VM gebruikt UEFI, twee processorkernen, 6 GiB RAM en een lege schijf van 64 GiB. Het minimum hangt af van de imagegrootte. Volg de [bouwhandleiding](docs/build.md) om de vingerafdruk van het certificaat onafhankelijk te controleren. Verifieer de handtekening van SHA256SUMS en alle bestanden. Het meegeleverde testcertificaat alleen bewijst de herkomst niet.

Start de ISO als virtuele optische schijf. Schrijf een toekomstige goedgekeurde hybride ISO met KDE ISO Image Writer naar een lege USB-stick. Controleer model en capaciteit. De hele inhoud wordt gewist.

De livesessie verliest wijzigingen bij afsluiten. Open **TuxOS installeren**, kies de taal en test het toetsenbord. Controleer regio en tijdzone. Kies een lege schijf, maak je account aan en controleer de partities. Met je bevestiging wordt de hele schijf gewist. Dualboot wordt nog niet ondersteund. Verwijder het medium bij de herstart na een geslaagde installatie.

## Apps en versleuteling

Dolphin, Konsole, Kate, Discover en Firefox uit Sid zijn inbegrepen. Flathub wordt per gebruiker ingesteld met lokale gegevens. Voor het downloaden van apps is internet nodig. Controleer de bron met `flatpak remotes --user`. Na de eerste configuratie wordt een bewust verwijderde bron niet opnieuw toegevoegd.

De eerste gebruiker krijgt sudo. systemd-homed beheert voor elke gebruiker een LUKS2-thuismap. Wijzig je wachtwoord met `homectl passwd`. Controleer de vrije ruimte voordat je met `sudo homectl create NAAM --storage=luks --fs-type=ext4` een gebruiker toevoegt. Plasmagebruikersbeheer vergt nog tests. Bij een vergrendeld scherm kunnen bestanden toegankelijk blijven. Meld je af en controleer `homectl inspect NAAM`. Bewaar een versleutelde reservekopie. Zonder herstelmethode kan verlies van je wachtwoord definitief zijn.

## Updates en herstel

Gebruik Tuxupdate voor het systeem en vermijd apt-upgrades. Twee plaatsen bevatten /usr en de verificatiegegevens. De ondertekende kernel selecteert de versie. Na een update is de vorige systemd-boot-vermelding bedoeld voor terugkeer zonder herstel van persoonlijke bestanden of blijvende instellingen. Het openbare kanaal en automatisch herstel zijn nog niet goedgekeurd.

Intel, AMD, Mesa, vrije NVIDIA-stuurprogramma’s, wifi, audio en printers vereisen praktijktests. Gesloten NVIDIA-modules ontbreken. De Secure Boot-fabriekssleutels vertrouwen het testcertificaat niet. Zie [beveiliging](docs/security.md) voor gegevens buiten je thuismap, [architectuur](docs/architecture.md) en [lokale builds en maandagtests](docs/build.md).

Eigen code valt onder [GPL-3.0-or-later](LICENSE). Licenties van derden blijven gelden. [Bronvermelding](branding/CREDITS) voor NASA, VibeOS en Tux van Larry Ewing.

## Verwante projecten

[Tuxphone](https://github.com/LiohMoeller/Tuxphone) · [Tuxupdate](https://github.com/LiohMoeller/Tuxupdate) · [Bijdragen](https://github.com/LiohMoeller/TuxOS/issues)
