# TuxOS

**Votre ordinateur. Avec Linux.**

TuxOS associe Debian Sid, Plasma 6 et Wayland pour les PC AMD64. Il partage Tuxupdate avec Tuxphone et s’installe sans téléphone, compte en ligne ni service distant.

![Installateur TuxOS sur le bureau live](docs/screenshots/TuxOS-20261217202918-fr.webp)

![Nouveau gestionnaire de connexion Plasma](docs/screenshots/TuxOS-20261217202918-greeter.webp)

[Bureau Plasma installé avec Discover](docs/screenshots/TuxOS-20261217202918-desktop.webp) · [Tuxupdate](docs/screenshots/TuxOS-20261217202918-tuxupdate.webp) · [Captures QEMU originales du build 27 (20261217202918)](https://github.com/LiohMoeller/TuxOS/actions/runs/50150181095)

> Version de développement. Aucune ISO n’est approuvée. Les [résultats de test](https://github.com/LiohMoeller/TuxOS/actions) sont temporaires. L’installation est limitée au disque de test dédié de QEMU.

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
