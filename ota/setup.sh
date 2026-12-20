#!/bin/bash
# Run once, as the repository owner, on your own Linux workstation.
set +x
set -euo pipefail
umask 077

readonly repo='LiohMoeller/TuxOS'
readonly repo_id=1499240780
readonly secret='TUXOS_OTA_SIGNING_V1'
readonly script_dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)"
readonly config="${XDG_CONFIG_HOME:-$HOME/.config}/tuxos"
readonly backup="$config/signing.tar.gpg"
readonly pins="$config/signing.fingerprints"
unset GH_REPO
export GH_HOST=github.com
export GH_DEBUG=
die() { printf 'TuxOS setup: %s\n' "$*" >&2; exit 1; }
[[ $# == 0 ]] || die 'No arguments accepted; the target is fixed.'
[[ $EUID != 0 ]] || die 'Run as your normal user, not with sudo.'
for cmd in gh gpg gpgconf gpgv openssl tar base64 flock sha256sum findmnt; do
    command -v "$cmd" >/dev/null || die "Missing command: $cmd"
done
[[ $(findmnt -n -o FSTYPE --target /dev/shm | sort -u) == tmpfs ]] || die '/dev/shm must be tmpfs.'
source "$script_dir/signing-bundle.sh"

check_target() {
    local target
    target=$(gh api --hostname github.com "repos/$repo" --jq '.full_name + " " + (.id|tostring)')
    [[ $target == "$repo $repo_id" ]] || die "Unexpected GitHub repository: $target"
}
existing_secret() {
    local names
    names=$(gh api --hostname github.com --paginate "repos/$repo/actions/secrets" --jq '.secrets[].name') || die 'Cannot list TuxOS repository secrets.'
    grep -Fxq "$secret" <<<"$names"
}
gh auth status -h github.com >/dev/null
check_target
if existing_secret; then
    echo "$secret already exists in $repo. Nothing was changed."
    if [[ ! -L "$config" && -f "$pins" && ! -L "$pins" ]]; then
        grep -E '^(GPG_FINGERPRINT=[0-9A-F]{40}|IMAGE_CERT_SHA256=[0-9a-f]{64})$' "$pins" || true
    fi
    exit 0
fi
[[ ! -L "$config" ]] || die 'Refusing symlinked TuxOS backup directory.'
mkdir -p "$config"
[[ -O "$config" && -d "$config" ]] || die 'TuxOS backup directory must belong to you.'
chmod 700 "$config"
[[ ! -L "$backup" && ! -L "$pins" && ! -L "$config/setup.lock" ]] || die 'Refusing symlinked backup, fingerprints or lock.'
exec 9>"$config/setup.lock"
flock -n 9 || die 'A TuxOS setup is already running.'
[[ -t 0 ]] || die 'Use an interactive terminal.'
export GPG_TTY="$(tty)"
printf 'Target: github.com/%s (repository ID %s)\nSecret: %s\nLocal encrypted backup: %s\n' "$repo" "$repo_id" "$secret" "$backup"
read -r -p 'Type TuxOS to continue: ' confirmation
[[ $confirmation == TuxOS ]] || die 'Cancelled.'

tmp=$(mktemp -d /dev/shm/tuxos-signing.XXXXXXXX)
cleanup() {
    for d in "$tmp"/gpg-*; do
        if [[ -d "$d" ]]; then gpgconf --homedir "$d" --kill all >/dev/null 2>&1 || true; fi
    done
    rm -rf -- "$tmp"
}
trap cleanup EXIT
trap 'exit 130' INT
trap 'exit 143' TERM
mkdir -m700 "$tmp"/{gpg-backup,gpg-generate,gpg-check,material,check}
export GNUPGHOME="$tmp/gpg-backup"
if [[ -e "$backup" ]]; then
    [[ -f "$backup" ]] || die 'Backup must be a regular file.'
    echo 'Restoring existing TuxOS keys from encrypted backup.'
    gpg --no-options --no-symkey-cache --output "$tmp/bundle" --decrypt "$backup"
else
    [[ ! -e "$pins" ]] || die 'Fingerprints exist. Restore the original backup; never generate replacement keys.'
    # Refuse to mint replacement signing keys if a release already exists.
    releases=$(gh api --hostname github.com --paginate "repos/$repo/releases" --jq '.[].tag_name')
    [[ -z "$releases" ]] ||
        die 'A TuxOS release exists. Restore the original signing backup first.'
    # If public fingerprints have been pinned in main, a backup is mandatory
    # even before the first release. The tree query must succeed.
    paths=$(gh api --hostname github.com "repos/$repo/git/trees/main?recursive=1" --jq '.tree[].path')
    if grep -Fxq 'ota/signing.fingerprints' <<<"$paths"; then
        die 'TuxOS signing fingerprints are already pinned. Restore the original backup first.'
    fi
    GNUPGHOME="$tmp/gpg-generate" tuxos_generate_bundle "$tmp/material" "$tmp/bundle"
    echo 'Choose a strong, unique passphrase for the encrypted TuxOS backup.'
    gpg --no-options --no-symkey-cache --symmetric --cipher-algo AES256 --output "$tmp/encrypted" "$tmp/bundle"
    echo 'Enter the backup passphrase again to verify recovery.'
    gpg --no-options --no-symkey-cache --decrypt "$tmp/encrypted" | cmp - "$tmp/bundle"
fi

tuxos_unpack_bundle "$tmp/bundle" "$tmp/check"
GNUPGHOME="$tmp/gpg-check" tuxos_validate_bundle "$tmp/check" > "$tmp/fingerprints"
if [[ -e "$pins" ]]; then cmp "$pins" "$tmp/fingerprints" || die 'Local fingerprints do not match the backup.'; fi
# Pin comparison against the repository if it already contains an identity.
paths=$(gh api --hostname github.com "repos/$repo/git/trees/main?recursive=1" --jq '.tree[].path')
if grep -Fxq 'ota/signing.fingerprints' <<<"$paths"; then
    gh api --hostname github.com "repos/$repo/contents/ota/signing.fingerprints?ref=main" --jq .content |
        base64 -d > "$tmp/remote-fingerprints"
    cmp "$tmp/fingerprints" "$tmp/remote-fingerprints" || die 'Signing identity differs from TuxOS main.'
fi
# Atomic, no-clobber installation in the backup directory, before any upload.
if [[ ! -e "$backup" ]]; then
    stage=$(mktemp "$config/.backup.XXXXXXXX")
    cp "$tmp/encrypted" "$stage"
    if ! ln -- "$stage" "$backup"; then rm -f -- "$stage"; die 'Backup already exists.'; fi
    rm -f -- "$stage"
fi
if [[ ! -e "$pins" ]]; then
    stage=$(mktemp "$config/.fingerprints.XXXXXXXX")
    cp "$tmp/fingerprints" "$stage"
    if ! ln -- "$stage" "$pins"; then rm -f -- "$stage"; die 'Fingerprints already exist.'; fi
    rm -f -- "$stage"
fi
echo "Verified encrypted backup: $backup"
# Recheck the exact repository and secret immediately before the only remote write.
check_target
if existing_secret; then die 'Secret appeared during setup; refusing to replace it.'; fi
base64 -w0 "$tmp/bundle" | gh secret set "$secret" --app actions -R "github.com/$repo"
existing_secret || die 'Secret upload could not be confirmed; keep the backup and retry.'
echo "TuxOS signing configured. Public fingerprints (safe to share):"
cat "$pins"
echo 'Keep the encrypted backup offline, and store the passphrase separately.'
