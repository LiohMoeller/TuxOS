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
key and a separate RSA-3072 image/EFI signing key and certificate in temporary,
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

## Build qualification, not release

Ordinary pull requests, pushes, scheduled builds and local builds keep the
existing ephemeral QA keys. No signing secret is supplied to those builds.
The explicit `persistent_signing` workflow-dispatch option on the official main
branch runs the same VM test with the dedicated secret. Both the public identity
and private/public key correspondence are checked before use. Secret material is
mounted read-only and removed from temporary storage after signing.

The existing `dist/test.pem` filename also contains the public certificate in a
persistent-key qualification build; it is not a public release or a claim that
firmware trusts this certificate. Current ISO/OTA artifacts remain **VM test
artifacts**. No OTA feed is published by this setup. The current sysupdate
transfers use a local inbox; network delivery, real-hardware installation and
release gating must be qualified separately.

Anyone authorised to change workflows that can read a repository secret can
potentially extract the key material. Restrict that access and review workflow
changes carefully.
