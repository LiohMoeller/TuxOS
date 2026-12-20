#!/bin/bash
# Shared by workstation setup and the isolated TuxOS build container.
# Callers must use a private directory and an isolated GNUPGHOME.
tuxos_uid='TuxOS Updates amd64'
tuxos_subject='CN=TuxOS Image Signing'

tuxos_gpg() { gpg --no-options --batch "$@"; }

tuxos_generate_bundle() (
    set -euo pipefail
    umask 077
    cd "$1"
    openssl req -new -newkey rsa:3072 -nodes -x509 -sha256 -days 3650 \
        -subj '/CN=TuxOS Image Signing/' -keyout image.key -out image.crt
    tuxos_gpg --pinentry-mode loopback --passphrase '' \
        --quick-generate-key "$tuxos_uid" ed25519 sign 0
    tuxos_gpg --export-secret-keys "$tuxos_uid" > ota.private
    tuxos_gpg --export "$tuxos_uid" > ota.public
    test -s ota.private && test -s ota.public
    tar -cf "$2" image.key image.crt ota.private ota.public
)

tuxos_unpack_bundle() (
    set -euo pipefail
    umask 077
    # Only read the four known entries, without extracting archive paths.
    [[ $(tar -tf "$1" | LC_ALL=C sort) == $'image.crt\nimage.key\nota.private\nota.public' ]]
    for name in image.key image.crt ota.private ota.public; do
        tar -xOf "$1" "$name" > "$2/$name"
        test -s "$2/$name"
    done
)

tuxos_validate_bundle() (
    set -euo pipefail
    umask 077
    cd "$1"
    local info signer actual subject
    # Require exactly one primary Ed25519 signing key with the TuxOS identity.
    info=$(tuxos_gpg --with-colons --show-keys ota.public)
    [[ $(awk -F: '$1=="pub"{n++} END{print n+0}' <<<"$info") == 1 ]]
    [[ $(awk -F: '$1=="pub"{print $4 ":" $17}' <<<"$info") == '22:ed25519' ]]
    [[ $(awk -F: '$1=="uid"{print $10}' <<<"$info") == "$tuxos_uid" ]]
    signer=$(awk -F: '$1=="fpr"{print $10;exit}' <<<"$info")
    [[ $signer =~ ^[0-9A-F]{40}$ ]]
    tuxos_gpg --import ota.public ota.private >&2
    actual=$(tuxos_gpg --with-colons --list-secret-keys | awk -F: '$1=="sec"{p=1;next} p && $1=="fpr"{print $10;p=0}')
    [[ $actual == "$signer" ]]
    # Prove possession of the exact private key, not just a matching UID.
    printf 'TuxOS signing self-test\n' > challenge
    tuxos_gpg --local-user "$signer!" --detach-sign -o challenge.gpg challenge
    gpgv --keyring "$PWD/ota.public" challenge.gpg challenge >&2
    rm -f challenge challenge.gpg
    subject=$(openssl x509 -in image.crt -noout -subject -nameopt RFC2253)
    [[ $subject == "subject=$tuxos_subject" ]]
    openssl x509 -in image.crt -checkend 2592000 -noout >&2
    openssl verify -CAfile image.crt image.crt >&2
    openssl x509 -in image.crt -pubkey -noout > cert.pub
    openssl pkey -in image.key -pubout > key.pub
    cmp cert.pub key.pub
    openssl pkey -pubin -in cert.pub -text -noout | grep -F 'Public-Key: (3072 bit)' >&2
    rm -f cert.pub key.pub
    printf 'GPG_FINGERPRINT=%s\n' "$signer"
    printf 'IMAGE_CERT_SHA256=%s\n' "$(openssl x509 -in image.crt -outform DER | sha256sum | cut -d' ' -f1)"
)
