# TuxOS signing setup (amd64)

This is separate from Tuxphone. The script never changes its repositories, keys,
OTA feeds, GPG home or GitHub secrets.

On your Debian workstation, install the dependencies (on RHEL, use the
equivalent packages):

```sh
sudo apt update
sudo apt install git gh gnupg gpgv pinentry-curses openssl util-linux tar coreutils
gh auth login --hostname github.com
git clone https://github.com/LiohMoeller/TuxOS.git
cd TuxOS
bash ota/setup.sh
```

If you are already authenticated or already have a checkout, reuse it and update
it to main. For least privilege, use a fine-grained GitHub token restricted to
**LiohMoeller/TuxOS** with repository Secrets read/write and Contents read access.
Do not pass tokens through chat. Run as your normal user, not root.

Confirm the target by typing `TuxOS`. The script generates one Ed25519 signing
key and a separate RSA-3072 media signing key and certificate in temporary,
private directories on tmpfs. It encrypts the bundle with AES-256 using a backup
passphrase you enter through GnuPG, verifies decryption, then uploads the original
bundle directly as the TuxOS-only repository secret `TUXOS_OTA_SIGNING_V1` via gh.
Private keys are not printed or written to the checkout. The CI bundle is
unpassphrased inside the encrypted backup so a non-interactive CI job can use it;
GitHub Actions secret protection and trusted workflow write access are crucial.

Keep the encrypted backup at
`~/.config/tuxos/signing.tar.gpg` (or under `$XDG_CONFIG_HOME/tuxos/`) offline and
keep its passphrase separately. Do not upload the backup to chat or commit it.
The script will not overwrite an existing remote secret or local backup. If an
upload fails, rerun with the same backup; never regenerate keys after publishing
an image. Do not run concurrent setups from different workstations.

Share only the two public lines from `signing.fingerprints`:

- GPG_FINGERPRINT (OpenPGP primary signing key)
- IMAGE_CERT_SHA256 (DER certificate SHA-256)

After independent comparison with your workstation, commit those exact two
lines as `ota/signing.fingerprints` on **TuxOS main**. Do not commit the private
bundle. No placeholder identity is accepted. A mismatch with the stored public
identity prevents signing and restoration.

## Normal feed and first public alpha

Regular pull requests use disposable QA keys. The official
main branch signs with the pinned keys. The `persistent_signing` input requests verification without publication.
The one-time initial public alpha is requested by `publish_alpha=true` on a
manual dispatch, or a deliberately approved main commit with the marker
`[tuxos-alpha-release]`. Such a build uses the pinned persistent keys and
publishes only after the complete CI checks. No scheduled build automatically
publishes the first alpha.

The build constructs separate QA and clean release initramfs/ISOs from the
same compressed system image. The automated installer harness is absent from
the public ISO and its manifest. CI boots the clean live image and exercises
installation, signed network update and rollback using the isolated QA image
on VirtIO, SATA and NVMe. Do not equate this with certification on physical PCs.

The regular HTTPS OTA source for AMD64 is the release tag `ota-amd64-bls-v1`.
Tuxupdate 0.1.0~alpha17 uses the systemd 263 ResourceProvider via its
socket-activated transport. Only large immutable system files may be cached in
the active user's encrypted home; metadata is always fetched and systemd still
verifies the signed manifest, payload checksums and version before activation.
The isolated VM overrides the URL with the provider's supported loopback test
source and must successfully acquire through the provider and install offline.
Resuming against the real public endpoint remains to be exercised on hardware.
Automatic background download policy remains Tuxupdate's existing Wi-Fi policy;
manual downloads also work over Ethernet.
The publisher checks the pinned identity, media and OTA signatures, all
checksums, the boot entry, kernel signature presence and dm-verity, and uploads and checks the complete draft
before opening the feed. It refuses to overwrite an existing tag/release.
The private keys never enter the publishing job. ISO files above GitHub's
2 GiB asset limit stop publication.
If upload leaves a draft due to failure, inspect it before any retry; do not
clobber a previously published feed.

The alpha is intended for trying installation on **spare AMD64 UEFI PCs**.
The installer erases the selected entire disk. Secure Boot with factory keys,
legacy BIOS, ARM and all hardware combinations are not certified. No automatic
firmware enrollment is performed. Later OTA promotions must be qualified and
preserve the existing feed and installed trust identity.

Anyone authorised to change workflows that can read a repository secret can
potentially extract the key material. Restrict that access and review workflow
changes carefully.

## Signed updates on the existing AMD64 channel

Keep `ota-amd64-bls-v1` as the default for compatible installations. A normal
main push publishes the ISO only. To promote the very same build to the existing
channel after qualification, include `[tuxos-ota-release]` in the approved merge
commit on main. Never combine it with the one-time alpha marker.

The follow-up job runs after the desktop tests and successful versioned ISO
publication. It checks the pinned keys, media, boot files, signed OTA payloads,
current signed feed and version ordering. It never uses private keys. The five
new resources are uploaded and verified first. Previous resources stay available.
The signed manifest only lists the newly offered version. Older signed manifest
pairs are archived by version, and the original tag, initial ISO and keys stay
in place. The current ISO has its own versioned release and checksums.

GitHub renames the two metadata assets separately. Clients may need to retry
during this short interval. Signature verification stays enabled. On a failed
switch the publisher tries to restore the previous pair by asset ID. If interrupted,
check the archived and staged pairs against the pinned public key and release
asset IDs before resuming. Never delete the channel or overwrite a payload.
