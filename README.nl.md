# TuxOS

**Je computer. Met Linux.**

[Deutsch](README.md) · [English](README.en.md) · [Français](README.fr.md) · [Italiano](README.it.md) · [Español](README.es.md) · Nederlands · [Português (Brasil)](README.pt-BR.md) · [日本語](README.ja.md)

TuxOS combineert **KDE Plasma** met een onveranderlijke Debian Sid-basis. Het bureaublad draait onder Wayland en blijft aanpasbaar. Installeer extra apps als Flatpaks in je eigen account met Discover. Je persoonlijke map is versleuteld met LUKS2.

TuxOS is de desktopvariant van Tuxphone. Beide projecten delen technische grondslagen en Tuxupdate. Je hebt geen smartphone, online account of clouddienst nodig.

## Computers en images

| Platform | Status |
| --- | --- |
| Intel- en AMD-pc’s (64 bit, UEFI) | In ontwikkeling |
| QEMU (AMD64, UEFI) | Getest in een VM |

> [!WARNING]
> TuxOS is in een vroege ontwikkelingsfase. Er is nog geen goedgekeurde ISO. Het installatieprogramma accepteert alleen de speciale virtuele testschijf. **De installatie wist de volledige doelschijf.** Gebruik nog geen werkcomputer.

[Builds en testresultaten](https://github.com/LiohMoeller/TuxOS/actions) · [QEMU-schermafbeeldingen van build 32](https://github.com/LiohMoeller/TuxOS/actions/runs/50163060542)

**Test-ISO voor QEMU (AMD64):** [Actuele CI-builds](https://github.com/LiohMoeller/TuxOS/actions/workflows/preview.yml) · [Geteste build 35](https://github.com/LiohMoeller/TuxOS/actions/runs/50261124669). Kies een geslaagde run van maximaal twee dagen oud en download `unqualified-ci-media` onder ‘Artifacts’ (GitHub-aanmelding vereist). Het archief bevat de ISO en controlebestanden. Artefacten verlopen na twee dagen. Uitsluitend voor geïsoleerde QEMU-test-VM’s; geen goedgekeurde ISO.

## TuxOS uitproberen in QEMU

Onze test-VM gebruikt UEFI, twee CPU-kernen, 6 GiB RAM en een lege virtuele SSD van 64 GiB. De minimale schijfgrootte hangt af van het image. Volg de [bouwhandleiding](docs/build.md) om een testimage te maken en handtekeningen en SHA-256-controlesommen te controleren. Een meegeleverd testcertificaat alleen bewijst geen authenticiteit.

Start de VM met de ISO als optisch station en kies de optie om TuxOS uit te proberen of te installeren. Wijzigingen in de livesessie verdwijnen bij afsluiten.

## TuxOS installeren met het grafische installatieprogramma

Open **TuxOS installeren** op het livebureaublad.

### 1. Taal kiezen

Het welkomstscherm introduceert TuxOS en begeleidt je door de installatie.

![Welkomstscherm van TuxOS (build 32)](docs/screenshots/TuxOS-20261217213544-nl.webp)

### 2. Toetsenbord en regio instellen

Kies de toetsenbordindeling en test speciale tekens. Kies daarna de regio en tijdzone.

### 3. Schijf kiezen en account maken

Selecteer de lege virtuele SSD. Maak je account, geef de computer een naam en kies een lang, uniek wachtwoord. Het ontgrendelt ook je versleutelde persoonlijke map.

### 4. Installatie bevestigen

Controleer de samenvatting en doelschijf. De installatie begint pas na je uitdrukkelijke bevestiging. Laat de computer aanstaan. Verwijder de ISO tijdens het herstarten na een geslaagde installatie.

## Eerste start

Meld je aan met je nieuwe account in Plasma Login Manager. KDE Plasma opent.

![Plasma-aanmelding (build 32)](docs/screenshots/TuxOS-20261217213544-greeter.webp)

Bewaar je wachtwoord veilig. Zonder wachtwoord of vooraf ingestelde herstelmethode kun je de toegang tot je bestanden verliezen. Bewaar afzonderlijke versleutelde back-ups.

## Apps installeren

TuxOS bevat Firefox, Dolphin, Konsole, Kate, Ark, Spectacle, Gwenview en Okular. Gebruik **Discover** voor Flatpaks van Flathub, dat voor je account wordt ingesteld. Als de lijst leeg is, controleer je internetverbinding en open Discover opnieuw. Met `flatpak remotes --user` bekijk je je persoonlijke bronnen.

![Discover op het geïnstalleerde Plasma-bureaublad (build 27)](docs/screenshots/TuxOS-20261217202918-desktop.webp)

## Hoe krijg ik updates?

Gebruik **Tuxupdate** voor systeemupdates en Discover voor apps. De onveranderlijke basis wordt als geheel bijgewerkt, niet via losse apt-pakketten. Twee systeemsleuven maken terugkeer naar de vorige beschikbare versie mogelijk; persoonlijke bestanden en instellingen worden niet teruggezet.

![Tuxupdate alpha8 – systeemupdate (build 32)](docs/screenshots/TuxOS-20261217213544-tuxupdate.webp)

De [workflow](https://github.com/LiohMoeller/TuxOS/actions/workflows/preview.yml) bouwt images bij relevante wijzigingen, handmatig en iedere maandag. Het openbare updatekanaal is nog niet goedgekeurd.

## Hulp en licenties

[Meld een probleem](https://github.com/LiohMoeller/TuxOS/issues) met de imageversie en foutmelding. Verwijder persoonlijke gegevens uit logs.

[Architectuur](docs/architecture.md) · [Beveiliging](docs/security.md) · [Tests](docs/validation.md)

Eigen code onder [GPL-3.0-or-later](LICENSE). Zie [beeldcredits](branding/CREDITS) voor afbeeldingen en pictogrammen.

Verwante projecten: [Tuxphone](https://github.com/LiohMoeller/Tuxphone) · [Tuxupdate](https://github.com/LiohMoeller/Tuxupdate)
