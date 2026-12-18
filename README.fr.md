# TuxOS

**Votre ordinateur. Avec Linux.**

[Deutsch](README.md) · [English](README.en.md) · Français · [Italiano](README.it.md) · [Español](README.es.md) · [Nederlands](README.nl.md) · [Português (Brasil)](README.pt-BR.md) · [日本語](README.ja.md)

TuxOS associe **KDE Plasma** à une base Debian Sid immuable. Le bureau fonctionne sous Wayland et reste personnalisable. Installez des applications supplémentaires sous forme de Flatpaks dans votre compte avec Discover. Votre dossier personnel est chiffré avec LUKS2.

TuxOS est le pendant de Tuxphone pour ordinateur. Les deux projets partagent des bases techniques et Tuxupdate. Aucun smartphone, compte en ligne ou service cloud n’est nécessaire.

## Ordinateurs et images

| Plateforme | État |
| --- | --- |
| PC Intel et AMD (64 bits, UEFI) | En développement |
| QEMU (AMD64, UEFI) | Testé en machine virtuelle |

> [!WARNING]
> TuxOS est en début de développement. Aucune ISO n’est encore approuvée. L’installateur accepte uniquement le disque virtuel de test dédié. **L’installation efface tout le disque cible.** N’utilisez pas encore un ordinateur de travail.

[Compilations et tests](https://github.com/LiohMoeller/TuxOS/actions) · [Captures QEMU du build 32](https://github.com/LiohMoeller/TuxOS/actions/runs/50163060542)

**ISO de test pour QEMU (AMD64) :** [Builds CI actuels](https://github.com/LiohMoeller/TuxOS/actions/workflows/preview.yml) · [Build 35 testé](https://github.com/LiohMoeller/TuxOS/actions/runs/50261124669). Choisissez une exécution réussie datant de moins de deux jours et téléchargez `unqualified-ci-media` dans « Artifacts » (connexion à GitHub requise). L’archive contient l’ISO et les fichiers de vérification. Les artefacts expirent après deux jours. Réservé aux VM QEMU de test isolées ; ISO non approuvée.

## Essayer TuxOS dans QEMU

Notre machine virtuelle de référence utilise UEFI, deux cœurs CPU, 6 Gio de RAM et un SSD virtuel vide de 64 Gio. La taille minimale dépend de l’image. Suivez le [guide de compilation](docs/build.md) pour créer une image de test et vérifier ses signatures et sommes SHA-256. Un certificat de test fourni ne suffit pas à établir l’authenticité.

Démarrez la VM avec l’ISO comme lecteur optique et choisissez l’option d’essai ou d’installation. Les modifications de la session live disparaissent à l’arrêt.

## Installer TuxOS avec l’assistant graphique

Ouvrez **Installer TuxOS** sur le bureau live.

### 1. Choisir la langue

L’écran d’accueil présente TuxOS et vous guide dans l’installation.

![Écran d’accueil de l’installateur TuxOS (build 32)](docs/screenshots/TuxOS-20261217213544-fr.webp)

### 2. Configurer le clavier et la région

Choisissez la disposition du clavier et testez les caractères spéciaux. Sélectionnez la région et le fuseau horaire.

### 3. Choisir le disque et créer un compte

Sélectionnez le SSD virtuel vide. Créez votre compte, nommez l’ordinateur et choisissez un mot de passe long et unique. Il permet aussi de déverrouiller votre dossier personnel chiffré.

### 4. Confirmer l’installation

Vérifiez le récapitulatif et le disque cible. L’installation ne commence qu’après votre confirmation explicite. Laissez l’ordinateur allumé et retirez l’ISO au redémarrage après réussite.

## Premier démarrage

Connectez-vous avec votre nouveau compte dans Plasma Login Manager. KDE Plasma s’ouvre.

![Écran de connexion Plasma (build 32)](docs/screenshots/TuxOS-20261217213544-greeter.webp)

Conservez votre mot de passe en lieu sûr. Sans lui ni méthode de récupération prévue, vous risquez de perdre vos données. Faites des sauvegardes chiffrées séparées.

## Installer des applications

Firefox, Dolphin, Konsole, Kate, Ark, Spectacle, Gwenview et Okular sont inclus. **Discover** permet d’installer et de mettre à jour les Flatpaks de Flathub, configuré pour votre compte. Si la liste est vide, vérifiez votre connexion et relancez Discover. La commande `flatpak remotes --user` affiche vos sources.

![Discover sur le bureau Plasma installé (build 27)](docs/screenshots/TuxOS-20261217202918-desktop.webp)

## Comment recevoir les mises à jour ?

Utilisez **Tuxupdate** pour le système et Discover pour les applications. La base immuable est mise à jour dans son ensemble, pas avec apt paquet par paquet. Deux emplacements système permettent de revenir à la version précédente disponible, sans restaurer vos fichiers ni réglages.

![Tuxupdate alpha8 – mise à jour du système (build 32)](docs/screenshots/TuxOS-20261217213544-tuxupdate.webp)

Le [workflow](https://github.com/LiohMoeller/TuxOS/actions/workflows/preview.yml) crée des images lors de changements pertinents, manuellement et chaque lundi. Le canal public n’est pas encore approuvé.

## Aide et licences

[Signalez un problème](https://github.com/LiohMoeller/TuxOS/issues) en indiquant la version de l’image et l’erreur, sans données personnelles dans les journaux.

[Architecture](docs/architecture.md) · [Sécurité](docs/security.md) · [Tests](docs/validation.md)

Code original sous [GPL-3.0-or-later](LICENSE). Consultez les [crédits](branding/CREDITS) des images et icônes.

Projets associés : [Tuxphone](https://github.com/LiohMoeller/Tuxphone) · [Tuxupdate](https://github.com/LiohMoeller/Tuxupdate)
