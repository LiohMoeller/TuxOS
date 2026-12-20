# TuxOS

**Votre ordinateur. Avec Linux.**

[Deutsch](README.md) · [English](README.en.md) · Français · [Italiano](README.it.md) · [Español](README.es.md) · [Nederlands](README.nl.md) · [Português (Brasil)](README.pt-BR.md) · [日本語](README.ja.md)

Avec TuxOS, nous souhaitons vous apporter la liberté de Linux sur votre ordinateur. Nous associons **KDE Plasma** à une base Debian Sid immuable, pour vous offrir un bureau sous Wayland que vous pouvez personnaliser à votre guise. Discover vous permet d’installer des applications Flatpak dans votre propre compte, tandis que LUKS2 protège votre dossier personnel par chiffrement.

Vous connaissez peut-être déjà Tuxphone, notre système Linux pour smartphones. TuxOS en est le pendant pour ordinateur et partage avec lui ses bases techniques et l’application Tuxupdate. Vous pouvez l’utiliser de manière autonome, sans smartphone, compte en ligne ni service cloud.

## Télécharger TuxOS

| Plateforme | État |
| --- | --- |
| PC Intel et AMD (64 bits, UEFI) | En développement |

Dès que la première ISO sera approuvée, vous la trouverez avec ses sommes de contrôle sur la [page des versions](https://github.com/LiohMoeller/TuxOS/releases).

> [!WARNING]
> TuxOS est en début de développement. Aucune ISO n’est encore approuvée. L’installateur accepte uniquement le disque virtuel de test dédié. **L’installation efface tout le disque cible.** N’utilisez pas encore un ordinateur de travail.

## Installer TuxOS avec l’assistant graphique

Lorsque vous souhaitez installer TuxOS, ouvrez **Installer TuxOS** depuis le bureau live. L’assistant graphique vous accompagne à chaque étape.

Ces captures originales proviennent du [build 119](https://github.com/LiohMoeller/TuxOS/actions/runs/50680319895), réalisé avec succès. L’accueil est en français ; les étapes suivantes montrent le système de test en anglais. Le disque et le compte sont des exemples.

### 1. Choisir la langue

Choisissez votre langue. L’écran d’accueil vous présente TuxOS et vous guide dans les étapes suivantes.

![Choisir la langue (Build 119)](docs/screenshots/installer-119/installer-fr.png)

### 2. Configurer le clavier

Choisissez la disposition de votre clavier physique et testez les lettres, chiffres et caractères spéciaux.

![Configurer le clavier (Build 119)](docs/screenshots/installer-119/keyboard.png)

### 3. Régler la région et l’heure

Sélectionnez votre région et votre fuseau horaire pour afficher correctement les dates, les nombres et l’heure.

![Régler la région et l’heure (Build 119)](docs/screenshots/installer-119/region.png)

### 4. Choisir le disque cible

Pour la version de test actuelle, sélectionnez le SSD virtuel vide. Vérifiez soigneusement son nom et sa capacité. **L’installation efface toutes les données du disque choisi.**

![Choisir le disque cible (Build 119)](docs/screenshots/installer-119/drive.png)

### 5. Créer votre compte

Indiquez votre nom, votre identifiant et le nom de l’ordinateur. Choisissez un mot de passe long et unique, qui servira à vous connecter et à déverrouiller votre dossier personnel chiffré avec LUKS2.

![Créer votre compte (Build 119)](docs/screenshots/installer-119/account.png)

### 6. Vérifier les réglages

Prenez le temps de relire le récapitulatif, notamment le disque cible. Confirmez explicitement que tout le disque peut être effacé avant de lancer l’installation.

![Vérifier les réglages (Build 119)](docs/screenshots/installer-119/review.png)

### 7. Installer TuxOS

L’assistant vérifie les signatures et configure le système. Laissez l’ordinateur allumé et ne retirez pas encore le support d’installation.

![Installer TuxOS (Build 119)](docs/screenshots/installer-119/installation.png)

### 8. Redémarrer

Une fois l’installation terminée avec succès, redémarrez l’ordinateur et retirez le support d’installation. Vous pourrez ensuite vous connecter à votre nouveau compte.

![Redémarrer (Build 119)](docs/screenshots/installer-119/complete.png)

## Premier démarrage

Après le redémarrage, connectez-vous avec votre nouveau compte dans Plasma Login Manager : votre bureau KDE Plasma vous accueille.

![Écran de connexion Plasma (build 32)](docs/screenshots/TuxOS-20261217213544-greeter.webp)

Veillez à conserver votre mot de passe en lieu sûr : sans celui-ci ou une méthode de récupération configurée au préalable, vous pourriez perdre l’accès à vos fichiers. Nous vous recommandons donc de conserver des sauvegardes chiffrées séparées de vos fichiers importants.

## Installer des applications

TuxOS vous propose déjà Firefox, Dolphin, Konsole, Kate, Ark, Spectacle, Gwenview et Okular. Si vous souhaitez d’autres applications, **Discover** vous permet d’installer et de mettre à jour les Flatpaks de Flathub, configuré pour votre compte. Si la liste est vide, vérifiez votre connexion Internet, puis relancez Discover. La commande `flatpak remotes --user` vous permet également de consulter vos sources.

![Discover sur le bureau Plasma installé (build 27)](docs/screenshots/TuxOS-20261217202918-desktop.webp)

## Comment recevoir les mises à jour ?

Pour maintenir votre ordinateur à jour, **Tuxupdate** s’occupe du système tandis que Discover gère les applications. Contrairement à une installation Debian classique, TuxOS actualise sa base immuable dans son ensemble, plutôt que de mettre à jour les paquets système un à un avec apt. Deux emplacements système permettent de revenir à la version précédente disponible si nécessaire, sans restaurer vos fichiers personnels ni vos réglages.

![Tuxupdate alpha8 – mise à jour du système (build 32)](docs/screenshots/TuxOS-20261217213544-tuxupdate.webp)

Le [workflow](https://github.com/LiohMoeller/TuxOS/actions/workflows/preview.yml) crée des images lors de changements pertinents, manuellement et chaque lundi. Le canal public n’est pas encore approuvé.

## Aide et licences

Nous serions heureux de connaître votre expérience avec TuxOS. Si quelque chose ne fonctionne pas comme prévu, vous pouvez [signaler un problème](https://github.com/LiohMoeller/TuxOS/issues) en précisant la version de l’image et le message d’erreur. Pensez à retirer vos données personnelles des journaux avant de les partager.

[Architecture](docs/architecture.md) · [Sécurité](docs/security.md) · [Tests](docs/validation.md)

Code original sous [GPL-3.0-or-later](LICENSE). Consultez les [crédits](branding/CREDITS) des images et icônes.

Projets associés : [Tuxphone](https://github.com/LiohMoeller/Tuxphone) · [Tuxupdate](https://github.com/LiohMoeller/Tuxupdate)

## Pour les développeurs et testeurs : essayer TuxOS dans QEMU

[Compilations et tests](https://github.com/LiohMoeller/TuxOS/actions) · [Captures QEMU du build 32](https://github.com/LiohMoeller/TuxOS/actions/runs/50163060542)

**ISO de test pour QEMU (AMD64) :** [Builds CI actuels](https://github.com/LiohMoeller/TuxOS/actions/workflows/preview.yml). Choisissez une exécution réussie datant de moins de deux jours et téléchargez `unqualified-ci-media` dans « Artifacts » (connexion à GitHub requise). L’archive contient l’ISO et les fichiers de vérification. Les artefacts expirent après deux jours. Réservé aux VM QEMU de test isolées ; ISO non approuvée.


Notre machine virtuelle de référence utilise UEFI, deux cœurs CPU, 6 Gio de RAM et un SSD virtuel vide de 64 Gio. La taille minimale dépend de l’image. Suivez le [guide de compilation](docs/build.md) pour créer une image de test et vérifier ses signatures et sommes SHA-256. Un certificat de test fourni ne suffit pas à établir l’authenticité.

Démarrez la VM avec l’ISO comme lecteur optique et choisissez l’option d’essai ou d’installation. Les modifications de la session live disparaissent à l’arrêt.

