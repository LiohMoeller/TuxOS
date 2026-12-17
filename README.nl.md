# TuxOS

**Je computer. Met Linux.**

TuxOS combineert Debian Sid, Plasma 6 en Wayland op AMD64-pc’s. Het deelt Tuxupdate met Tuxphone. Voor de installatie zijn geen telefoon, online account of clouddienst nodig.

![TuxOS-installatieprogramma op het livebureaublad](docs/screenshots/TuxOS-20261217202918-nl.webp)

![Nieuwe Plasma-aanmeldbeheerder](docs/screenshots/TuxOS-20261217202918-greeter.webp)

[Geïnstalleerd Plasma-bureaublad met Discover](docs/screenshots/TuxOS-20261217202918-desktop.webp) · [Tuxupdate](docs/screenshots/TuxOS-20261217202918-tuxupdate.webp) · [Originele QEMU-schermafbeeldingen van build 27 (20261217202918)](https://github.com/LiohMoeller/TuxOS/actions/runs/50150181095)

> In ontwikkeling. Er is nog geen goedgekeurde ISO. De [testresultaten](https://github.com/LiohMoeller/TuxOS/actions) zijn tijdelijk. Alleen de speciale testschijf in QEMU wordt aanvaard.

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
