# TuxOS

**Je computer. Met Linux.**

[Deutsch](README.md) · [English](README.en.md) · [Français](README.fr.md) · [Italiano](README.it.md) · [Español](README.es.md) · Nederlands · [Português (Brasil)](README.pt-BR.md) · [日本語](README.ja.md)

Met TuxOS willen we de vrijheid van Linux naar je computer brengen. We combineren **KDE Plasma** met een onveranderlijke Debian Sid-basis, zodat je een bureaublad hebt dat onder Wayland draait en dat je helemaal naar wens kunt aanpassen. Via Discover installeer je extra Flatpak-apps in je eigen account, terwijl LUKS2 je persoonlijke map met versleuteling beschermt.

Misschien ken je [Tuxphone](https://tuxphone.spacefun.ch/) al, ons Linux-systeem voor smartphones. TuxOS is de desktopvariant en deelt zowel de technische grondslag als de Tuxupdate-app met Tuxphone. Je kunt TuxOS zelfstandig gebruiken, zonder smartphone, online account of clouddienst.

## TuxOS downloaden

| Platform | Status |
| --- | --- |
| Intel- en AMD-pc’s (64 bit, UEFI) | Release |

Gebruik je een versie met UKI? Maak dan een reservekopie en installeer TuxOS opnieuw. Als de firmware de shim van Debian vertrouwt, kun je Secure Boot gebruiken zonder een TuxOS-sleutel te registreren. De kernelhandtekening dekt het aparte initramfs en de opstartparameters niet.

**UEFI vereist:** TuxOS start uitsluitend in UEFI-modus. Opstarten via klassiek BIOS (Legacy Boot) wordt niet ondersteund. Schakel UEFI ook in virtuele machines in, bijvoorbeeld via OVMF in QEMU/KVM.

**[ISO downloaden · Controlesommen](https://github.com/LiohMoeller/TuxOS/releases/latest)** · [Alle versies](https://github.com/LiohMoeller/TuxOS/releases)

> [!WARNING]
> De installatie wist de volledige geselecteerde schijf. Gebruik een lege virtuele schijf. De installatie is getest in QEMU met VirtIO, SATA en NVMe.

## TuxOS installeren met het grafische installatieprogramma

Als je TuxOS wilt installeren, open je **TuxOS installeren** op het livebureaublad. Het grafische installatieprogramma begeleidt je stap voor stap.

### 1. Kies je taal

Kies je voorkeurstaal. Het welkomstscherm stelt TuxOS aan je voor en begeleidt je bij de volgende stappen.

![Kies je taal](docs/screenshots/installer-current/installer-nl.png)

### 2. Stel je toetsenbord in

Kies de indeling van je fysieke toetsenbord en test letters, cijfers en speciale tekens in het invoerveld.

![Stel je toetsenbord in](docs/screenshots/installer-current/keyboard.png)

### 3. Stel regio en tijd in

Kies je regio en tijdzone, zodat datums, getallen en tijden juist worden weergegeven.

![Stel regio en tijd in](docs/screenshots/installer-current/region.png)

### 4. Selecteer de doelschijf

Kies de schijf waarop je TuxOS wilt installeren. Controleer aan de hand van de naam en de grootte of je de juiste schijf hebt gekozen. **De installatie wist alle gegevens op de gekozen schijf.**

![Selecteer de doelschijf](docs/screenshots/installer-current/drive.png)

### 5. Maak je account aan

Vul je naam, gebruikersnaam en computernaam in. Kies een lang, uniek wachtwoord waarmee je je aanmeldt en je met LUKS2 versleutelde persoonlijke map ontgrendelt.

![Maak je account aan](docs/screenshots/installer-current/account.png)

### 6. Controleer de instellingen

Neem even de tijd om de samenvatting te lezen en let vooral op de doelschijf. Bevestig uitdrukkelijk dat de hele schijf mag worden gewist voordat je de installatie start.

![Controleer de instellingen](docs/screenshots/installer-current/review.png)

### 7. Installeer TuxOS

Het installatieprogramma controleert handtekeningen en stelt het systeem in. Laat de computer aanstaan en verwijder het installatiemedium nog niet.

![Installeer TuxOS](docs/screenshots/installer-current/installation.png)

### 8. Herstart

Wanneer de installatie succesvol is voltooid, herstart je de computer en verwijder je het installatiemedium. Daarna kun je je aanmelden met je nieuwe account.

![Herstart](docs/screenshots/installer-current/complete.png)

## Eerste start

Meld je na het herstarten met je nieuwe account aan in Plasma Login Manager, waarna je KDE Plasma-bureaublad je verwelkomt.

![Plasma-aanmelding](docs/screenshots/desktop-current/greeter-1.png)

Bewaar je wachtwoord op een veilige plek, want zonder dit wachtwoord kun je de toegang tot je bestanden verliezen. We raden daarom aan belangrijke bestanden ook afzonderlijk en versleuteld te back-uppen.

## Apps installeren

TuxOS bevat al verschillende apps, waaronder Firefox, Dolphin, Konsole, Kate, Ark, Spectacle, Gwenview en Okular. Wil je er meer, dan kun je met **Discover** Flatpaks van Flathub installeren en bijwerken; Flathub wordt voor je account ingesteld. Als de lijst leeg is, controleer dan je internetverbinding en open Discover opnieuw. Met `flatpak remotes --user` kun je ook bekijken welke bronnen voor je account zijn ingesteld.

![Discover op het geïnstalleerde Plasma-bureaublad](docs/screenshots/desktop-current/plasma-discover.png)

## Hoe krijg ik updates?

Om je computer actueel te houden zorgt **Tuxupdate** voor systeemupdates, terwijl Discover je apps bijwerkt. Anders dan bij een traditionele Debian-installatie werkt TuxOS de onveranderlijke basis als geheel bij in plaats van losse systeempakketten met apt. Dankzij twee systeemsleuven kun je zo nodig terugkeren naar de vorige beschikbare versie, zonder je persoonlijke bestanden of instellingen terug te zetten.

![Tuxupdate – systeemupdate](docs/screenshots/desktop-current/tuxupdate.png)

De [workflow](https://github.com/LiohMoeller/TuxOS/actions/workflows/preview.yml) bouwt images bij relevante wijzigingen, handmatig en iedere maandag.

## Hulp en licenties

We horen graag hoe je TuxOS ervaart. Werkt iets niet zoals verwacht, dan kun je [een probleem melden](https://github.com/LiohMoeller/TuxOS/issues) met de imageversie en de foutmelding. Vergeet niet persoonlijke gegevens uit de logs te verwijderen voordat je ze deelt.

[Architectuur](docs/architecture.md) · [Beveiliging](docs/security.md) · [Tests](docs/validation.md)

Eigen code onder [GPL-3.0-or-later](LICENSE). Zie [beeldcredits](branding/CREDITS) voor afbeeldingen en pictogrammen.

Verwante projecten: [Tuxphone](https://tuxphone.spacefun.ch/) · [Tuxupdate](https://github.com/LiohMoeller/Tuxupdate)

## Voor ontwikkelaars en testers: TuxOS uitproberen in QEMU

[Builds en testresultaten](https://github.com/LiohMoeller/TuxOS/actions)

[Alle versies · ISO · Controlesommen](https://github.com/LiohMoeller/TuxOS/releases)

Onze test-VM gebruikt UEFI, twee CPU-kernen, 6 GiB RAM en een lege virtuele SSD van 64 GiB. De minimale schijfgrootte hangt af van het image. Volg de [bouwhandleiding](docs/build.md) om een testimage te maken en handtekeningen en SHA-256-controlesommen te controleren. Een meegeleverd testcertificaat alleen bewijst geen authenticiteit.

Start de VM met de ISO als optisch station en kies **TuxOS Live**. Wijzigingen in de livesessie verdwijnen bij afsluiten.
