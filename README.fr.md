# TuxOS

**Votre ordinateur. Avec Linux.**

[Deutsch](README.md) · [English](README.en.md) · [Français](README.fr.md) · [Italiano](README.it.md) · [Español](README.es.md) · [Nederlands](README.nl.md) · [Português](README.pt-BR.md) · [日本語](README.ja.md)

TuxOS est un système Linux moderne pour PC et ordinateurs portables AMD64. Il associe l’actualité de Debian Sid à KDE Plasma 6 et Wayland. Le système de base en lecture seule est vérifié par dm-verity. Installez les applications Flatpak avec Discover ; Tuxupdate gère les mises à jour système. TuxOS est le pendant de Tuxphone pour ordinateur et partage ses fondations techniques. Aucun téléphone, compte en ligne ni service cloud n’est nécessaire.

> **État du développement:** Alpha technique : le démarrage live, l’installation, le redémarrage, la connexion, Discover, la mise à jour et le retour à la version précédente ont été testés avec succès dans QEMU. Aucune ISO n’est approuvée. L’installateur accepte uniquement le disque de test dédié ; le canal de production et le matériel physique ne sont pas validés. N’utilisez pas ces images sur un ordinateur de travail. [Résultats des tests](https://github.com/LiohMoeller/TuxOS/actions/runs/49836977307) · [Code source](https://github.com/LiohMoeller/TuxOS)

[Site du projet](https://liohmoeller.github.io/TuxOS/fr/) · [Résultats des tests / QEMU](docs/validation.md)

## Captures réelles de QEMU

![Ancien installateur · Accueil](docs/screenshots/TuxOS-20261216134600-fr.png)

*Ces captures présentent une version antérieure, et non le nouvel installateur.*

[Ancien installateur · Installation terminée](docs/screenshots/TuxOS-20261216140152-installed.png) · [Connexion Plasma après démarrage du SSD virtuel](docs/screenshots/TuxOS-20261216144024-greeter.png)

## Installation

La machine de référence utilise UEFI, deux cœurs, 6 Gio de mémoire et un disque vide de 64 Gio. Le minimum dépend de l’image. Suivez le [guide de compilation](docs/build.md) pour comparer l’empreinte du certificat à une source indépendante, vérifier la signature de SHA256SUMS et contrôler les fichiers. Un certificat de test joint ne suffit pas à garantir la provenance.

Démarrez l’ISO comme disque optique dans la machine virtuelle. Pour une future image hybride approuvée, écrivez l’image complète avec KDE ISO Image Writer sur une clé USB vide. Vérifiez son modèle et sa capacité. Son contenu sera effacé.

La session live perd ses modifications à l’arrêt. Ouvrez **Installer TuxOS**, choisissez la langue et testez le clavier. Les variantes suisses de l’allemand, du français et de l’italien sont disponibles. Vérifiez le fuseau horaire et le disque. Créez votre compte et vérifiez le partitionnement. La confirmation autorise l’effacement du disque entier. Le double démarrage reste indisponible. Retirez le support au redémarrage après une installation réussie.

## Applications et chiffrement

Dolphin, Konsole, Kate, Discover et Firefox de Sid sont inclus. Flathub est configuré pour chaque utilisateur à partir de données locales. Le téléchargement des applications nécessite Internet. Vérifiez la source avec `flatpak remotes --user`. Une suppression volontaire est conservée après l’initialisation.

Le premier compte dispose de sudo. Chaque utilisateur de systemd-homed possède un dossier personnel LUKS2. Utilisez `homectl passwd` pour changer le mot de passe et `sudo homectl create NOM --storage=luks --fs-type=ext4` pour ajouter un compte après vérification de l’espace libre. La gestion des comptes Plasma reste à valider. Le verrouillage de l’écran peut laisser le dossier ouvert. Déconnectez-vous et vérifiez avec `homectl inspect NOM`. Sans moyen de récupération, un mot de passe perdu peut rendre les fichiers inaccessibles. Conservez une sauvegarde chiffrée.

## Mises à jour et récupération

Utilisez Tuxupdate pour le système et évitez les mises à niveau apt. Deux emplacements accueillent /usr et les arbres de vérification. Le noyau signé sélectionne une version. Après une mise à jour, l’ancienne entrée systemd-boot doit permettre de revenir au système précédent. Les fichiers personnels et les paramètres persistants restent inchangés. Le canal public et le retour automatique restent à qualifier.

Intel, AMD, Mesa, pilotes NVIDIA libres, Wi-Fi, audio et impression attendent des essais matériels. Aucun module propriétaire NVIDIA. Les clés Secure Boot d’usine ne reconnaissent pas le certificat de test. Consultez la [sécurité](docs/security.md) pour les données hors du dossier personnel, l’[architecture](docs/architecture.md) et les [tests et compilations du lundi](docs/build.md).

Le code original est sous [GPL-3.0-or-later](LICENSE). Les licences tierces restent applicables. [Crédits](branding/CREDITS) pour la NASA, VibeOS et Tux de Larry Ewing.

## Projets associés

[Tuxphone](https://github.com/LiohMoeller/Tuxphone) · [Tuxupdate](https://github.com/LiohMoeller/Tuxupdate) · [Participer](https://github.com/LiohMoeller/TuxOS/issues)
