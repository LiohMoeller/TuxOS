#!/bin/bash
# Sourced only by scripts/build, after the ordinary mkosi base build.
set +x
set -euo pipefail
umask 077
source ota/signing-bundle.sh
[[ -s /run/tuxos-signing ]] || { echo 'Missing TuxOS signing secret.' >&2; exit 1; }
[[ -s ota/signing.fingerprints ]] || { echo 'Pin the public TuxOS signing fingerprints first.' >&2; exit 1; }
base64 -d /run/tuxos-signing > "$keys/bundle"
tuxos_unpack_bundle "$keys/bundle" "$keys"
tuxos_validate_bundle "$keys" > "$keys/fingerprints"
cmp "$keys/fingerprints" ota/signing.fingerprints
rm -f "$keys/bundle" "$keys/ota.private"
mv "$keys/image.key" "$keys/key"
install -m644 "$keys/image.crt" dist/test.pem
install -m644 "$keys/ota.public" work/update-key.gpg
echo 'TuxOS persistent signing identity verified:'
cat "$keys/fingerprints"
umask 022
