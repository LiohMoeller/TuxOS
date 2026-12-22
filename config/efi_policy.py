"""Offline checks for the exact, independently reviewed Debian EFI binaries."""
from hashlib import sha256
import struct
from uuid import UUID


def require(condition, message):
    if not condition:
        raise ValueError(message)


def signatures(data):
    """Strict EFI_SIGNATURE_LIST reader. Never silently skip an unknown dbx format."""
    while data:
        kind, size, header, width = struct.unpack_from("<16sIII", data)
        start = 28 + header
        require(start < size <= len(data) and width > 16 and not (size-start) % width,
                "Malformed EFI signature list")
        for offset in range(start, size, width):
            yield str(UUID(bytes_le=kind)), data[offset+16:offset+width]
        data = data[size:]


X509 = "a5c059a1-94e4-4aa7-87b5-ab155c2bf072"
SHA256 = "c1c41626-504c-4092-aca9-41f936934328"
X509_SHA256 = "3bd2a492-96c0-4079-b420-fcf98ef103ed"


def check_policy(pairs, db, dbx, sbat, secure):
    floors = {}
    if sbat:
        rows = sbat.rstrip(b"\0").decode("ascii").splitlines()
        require(rows and rows[0].startswith("sbat,1,"), "Unsupported SBAT policy")
        for row in rows[1:]:
            name, value = row.split(",")
            require(name and value.isdecimal(), "Invalid SBAT generation")
            floors[name] = max(floors.get(name, 0), int(value))
    elif secure:
        raise ValueError("No runtime SBAT policy")
    for pair in pairs:
        # Assume the strictest embedded policy, even if firmware currently uses auto.
        for policy in pair["policies"]:
            for name, level in policy.items():
                floors[name] = max(floors.get(name, 0), level)
    trusted = {sha256(blob).hexdigest() for kind, blob in signatures(db) if kind == X509}
    denied = set()
    for kind, blob in signatures(dbx):
        if kind == X509:
            denied.add(sha256(blob).hexdigest())
        elif kind == SHA256 and len(blob) == 32:
            denied.add(blob.hex())
        elif kind == X509_SHA256 and len(blob) == 48:
            denied.add(blob[:32].hex())
        else:
            raise ValueError("Unsupported dbx entry")
    for pair in pairs:
        for role in ("shim", "loader"):
            item = pair[role]
            require(all(level >= floors.get(name, 0) for name, level in item["sbat"].items()),
                    "SBAT would invalidate a boot path")
            require(item["authenticode"] not in denied and
                    not any(value in denied for chain in item["certificates"] for value in chain),
                    "Boot component or certificate in dbx")
        if secure or db:
            require(any(cert[0] in trusted for cert in pair["shim"]["certificates"]),
                    "No matching firmware CA for shim")


def fingerprint(pair):
    return tuple(pair[k]["sha256"] for k in ("shim", "loader"))
