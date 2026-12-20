# TuxOS

**Je computer. Met Linux.**

[Deutsch](README.md) · [English](README.en.md) · [Français](README.fr.md) · [Italiano](README.it.md) · [Español](README.es.md) · Nederlands · [Português (Brasil)](README.pt-BR.md) · [日本語](README.ja.md)

Met TuxOS willen we de vrijheid van Linux naar je computer brengen. We combineren **KDE Plasma** met een onveranderlijke Debian Sid-basis, zodat je een bureaublad hebt dat onder Wayland draait en dat je helemaal naar wens kunt aanpassen. Via Discover installeer je extra Flatpak-apps in je eigen account, terwijl LUKS2 je persoonlijke map met versleuteling beschermt.

Misschien ken je Tuxphone al, ons Linux-systeem voor smartphones. TuxOS is de desktopvariant en deelt zowel de technische grondslag als de Tuxupdate-app met Tuxphone. Je kunt TuxOS zelfstandig gebruiken, zonder smartphone, online account of clouddienst.

## TuxOS downloaden

| Platform | Status |
| --- | --- |
| Intel- en AMD-pc’s (64 bit, UEFI) | In ontwikkeling |

Zodra de eerste ISO is goedgekeurd, vind je deze samen met de controlesommen op de [releasepagina](https://github.com/LiohMoeller/TuxOS/releases).

> [!WARNING]
> TuxOS is in een vroege ontwikkelingsfase. Er is nog geen goedgekeurde ISO. Het installatieprogramma accepteert alleen de speciale virtuele testschijf. **De installatie wist de volledige doelschijf.** Gebruik nog geen werkcomputer.

## TuxOS installeren met het grafische installatieprogramma

Als je TuxOS wilt installeren, open je **TuxOS installeren** op het livebureaublad. Het grafische installatieprogramma begeleidt je stap voor stap.

Deze originele schermafbeeldingen komen uit de geslaagde [build 104](https://github.com/LiohMoeller/TuxOS/actions/runs/50674920732). Het welkomstscherm is Nederlands; de volgende stappen tonen het Engelstalige testsysteem. De schijf- en accountgegevens zijn voorbeelden.

### 1. Kies je taal

Kies je voorkeurstaal. Het welkomstscherm stelt TuxOS aan je voor en begeleidt je bij de volgende stappen.

![Kies je taal (Build 104)](docs/screenshots/installer-104/installer-nl.png)

### 2. Stel je toetsenbord in

Kies de indeling van je fysieke toetsenbord en test letters, cijfers en speciale tekens in het invoerveld.

![Stel je toetsenbord in (Build 104)](docs/screenshots/installer-104/keyboard.png)

### 3. Stel regio en tijd in

Kies je regio en tijdzone, zodat datums, getallen en tijden juist worden weergegeven.

![Stel regio en tijd in (Build 104)](docs/screenshots/installer-104/region.png)

### 4. Selecteer de doelschijf

Kies voor de huidige testversie de lege virtuele SSD. Controleer de naam en grootte van de schijf. **De installatie wist alle gegevens op de gekozen schijf.**

![Selecteer de doelschijf (Build 104)](docs/screenshots/installer-104/drive.png)

### 5. Maak je account aan

Vul je naam, gebruikersnaam en computernaam in. Kies een lang, uniek wachtwoord waarmee je je aanmeldt en je met LUKS2 versleutelde persoonlijke map ontgrendelt.

![Maak je account aan (Build 104)](docs/screenshots/installer-104/account.png)

### 6. Controleer de instellingen

Neem even de tijd om de samenvatting te lezen en let vooral op de doelschijf. Bevestig uitdrukkelijk dat de hele schijf mag worden gewist voordat je de installatie start.

![Controleer de instellingen (Build 104)](docs/screenshots/installer-104/review.png)

### 7. Installeer TuxOS

Het installatieprogramma controleert handtekeningen en stelt het systeem in. Laat de computer aanstaan en verwijder het installatiemedium nog niet.

![Installeer TuxOS (Build 104)](docs/screenshots/installer-104/installation.png)

### 8. Herstart

Wanneer de installatie succesvol is voltooid, herstart je de computer en verwijder je het installatiemedium. Daarna kun je je aanmelden met je nieuwe account.

![Herstart (Build 104)](docs/screenshots/installer-104/complete.png)

## Eerste start

Meld je na het herstarten met je nieuwe account aan in Plasma Login Manager, waarna je KDE Plasma-bureaublad je verwelkomt.

![Plasma-aanmelding (build 32)](docs/screenshots/TuxOS-20261217213544-greeter.webp)

Bewaar je wachtwoord op een veilige plek, want zonder dit wachtwoord of een vooraf ingestelde herstelmethode kun je de toegang tot je bestanden verliezen. We raden daarom aan belangrijke bestanden ook afzonderlijk en versleuteld te back-uppen.

## Apps installeren

TuxOS bevat al verschillende apps, waaronder Firefox, Dolphin, Konsole, Kate, Ark, Spectacle, Gwenview en Okular. Wil je er meer, dan kun je met **Discover** Flatpaks van Flathub installeren en bijwerken; Flathub wordt voor je account ingesteld. Als de lijst leeg is, controleer dan je internetverbinding en open Discover opnieuw. Met `flatpak remotes --user` kun je ook bekijken welke bronnen voor je account zijn ingesteld.

![Discover op het geïnstalleerde Plasma-bureaublad (build 27)](docs/screenshots/TuxOS-20261217202918-desktop.webp)

## Hoe krijg ik updates?

Om je computer actueel te houden zorgt **Tuxupdate** voor systeemupdates, terwijl Discover je apps bijwerkt. Anders dan bij een traditionele Debian-installatie werkt TuxOS de onveranderlijke basis als geheel bij in plaats van losse systeempakketten met apt. Dankzij twee systeemsleuven kun je zo nodig terugkeren naar de vorige beschikbare versie, zonder je persoonlijke bestanden of instellingen terug te zetten.

![Tuxupdate alpha8 – systeemupdate (build 32)](docs/screenshots/TuxOS-20261217213544-tuxupdate.webp)

De [workflow](https://github.com/LiohMoeller/TuxOS/actions/workflows/preview.yml) bouwt images bij relevante wijzigingen, handmatig en iedere maandag. Het openbare updatekanaal is nog niet goedgekeurd.

## Hulp en licenties

We horen graag hoe je TuxOS ervaart. Werkt iets niet zoals verwacht, dan kun je [een probleem melden](https://github.com/LiohMoeller/TuxOS/issues) met de imageversie en de foutmelding. Vergeet niet persoonlijke gegevens uit de logs te verwijderen voordat je ze deelt.

[Architectuur](docs/architecture.md) · [Beveiliging](docs/security.md) · [Tests](docs/validation.md)

Eigen code onder [GPL-3.0-or-later](LICENSE). Zie [beeldcredits](branding/CREDITS) voor afbeeldingen en pictogrammen.

Verwante projecten: [Tuxphone](https://github.com/LiohMoeller/Tuxphone) · [Tuxupdate](https://github.com/LiohMoeller/Tuxupdate)

## Voor ontwikkelaars en testers: TuxOS uitproberen in QEMU

[Builds en testresultaten](https://github.com/LiohMoeller/TuxOS/actions) · [QEMU-schermafbeeldingen van build 32](https://github.com/LiohMoeller/TuxOS/actions/runs/50163060542)

**Test-ISO voor QEMU (AMD64):** [Actuele CI-builds](https://github.com/LiohMoeller/TuxOS/actions/workflows/preview.yml). Kies een geslaagde run van maximaal twee dagen oud en download `unqualified-ci-media` onder ‘Artifacts’ (GitHub-aanmelding vereist). Het archief bevat de ISO en controlebestanden. Artefacten verlopen na twee dagen. Uitsluitend voor geïsoleerde QEMU-test-VM’s; geen goedgekeurde ISO.


Onze test-VM gebruikt UEFI, twee CPU-kernen, 6 GiB RAM en een lege virtuele SSD van 64 GiB. De minimale schijfgrootte hangt af van het image. Volg de [bouwhandleiding](docs/build.md) om een testimage te maken en handtekeningen en SHA-256-controlesommen te controleren. Een meegeleverd testcertificaat alleen bewijst geen authenticiteit.

Start de VM met de ISO als optisch station en kies de optie om TuxOS uit te proberen of te installeren. Wijzigingen in de livesessie verdwijnen bij afsluiten.

