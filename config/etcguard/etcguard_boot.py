"""Conservative A/B compatibility evidence for installed TuxOS.

The currently running /usr is from the initramfs's dm-verity mapping. A
previous slot is migration-aware only if it previously booted this protocol
and its verified image identity still matches the selectable rollback entry.
This is an availability guard, not an alternative to Secure Boot or verity.
"""
import os
from pathlib import Path
import re

_VERSION=re.compile(r'[0-9]{14}\Z')
_HASH=re.compile(r'[0-9a-f]{64}\Z')
_ENTRY=re.compile(r'tuxos_([0-9]{14})(?:\+[0-9]+(?:-[0-9]+)?)?\.conf\Z')


def _identity(slot,root_hash):
    if not isinstance(slot,str) or not isinstance(root_hash,str) or not _VERSION.fullmatch(slot) or not _HASH.fullmatch(root_hash):
        raise ValueError('invalid boot identity')
    return {'image':slot,'hash':root_hash}


def cmdline_identity(cmdline):
    fields=cmdline.split()
    slot,=[v.partition('=')[2] for v in fields if v.startswith('tuxos.slot=')]
    root_hash,=[v.partition('=')[2] for v in fields if v.startswith('tuxos.hash=')]
    return _identity(slot,root_hash)


def entry_identity(name,text):
    match=_ENTRY.fullmatch(name)
    if not match:raise ValueError('invalid TuxOS entry')
    fields={}
    for line in text.splitlines():
        if not line.strip() or line.lstrip().startswith('#'):continue
        key,sep,value=line.partition(' ')
        if not sep or key in fields:raise ValueError('ambiguous BLS entry')
        fields[key]=value.strip()
    slot=match.group(1)
    if (fields.get('version')!=slot or fields.get('linux')!=f'/EFI/TuxOS/tuxos_{slot}.linux'
            or fields.get('initrd')!=f'/EFI/TuxOS/tuxos_{slot}.initrd'):
        raise ValueError('mismatched boot files')
    identity=cmdline_identity(fields.get('options',''))
    if identity['image']!=slot:raise ValueError('mismatched boot version')
    return identity


def context(cmdline,image,entries):
    """Parse already read trusted local boot observations. No writes."""
    current=cmdline_identity(cmdline)
    if current['image']!=image:raise ValueError('manifest/slot mismatch')
    known={}
    for name,text in entries.items():
        if not name.startswith('tuxos_') or not name.endswith('.conf'):continue
        identity=entry_identity(name,text)
        if identity['image'] in known:raise ValueError('duplicate version entry')
        known[identity['image']]=identity['hash']
    if len(known)>2 or known.get(image)!=current['hash']:raise ValueError('ambiguous or absent boot set')
    return {'current':current,'entries':known}


def collect(image):
    """Fail closed on any unavailable/malformed real installed boot evidence."""
    try:
        usr=Path('/usr');esp=Path('/efi')
        if not usr.is_mount() or not (os.statvfs(usr).f_flag & os.ST_RDONLY) or not esp.is_mount():
            return None
        # The same verified squashfs is bind-mounted from the initramfs.
        verity=Path('/run/tuxos-base')
        if not verity.is_mount() or usr.stat().st_dev!=verity.stat().st_dev or not (os.statvfs(verity).f_flag & os.ST_RDONLY):
            return None
        entries={}
        for path in (esp/'loader/entries').iterdir():
            if not path.name.startswith('tuxos_') or not path.name.endswith('.conf'):continue
            if path.is_symlink() or not path.is_file() or path.stat().st_size>8192:
                return None
            entries[path.name]=path.read_text()
        return context(Path('/proc/cmdline').read_text(),image,entries)
    except (OSError,ValueError,UnicodeError):
        return None


def replacement_allowed(prior,prior_image,boot):
    if not isinstance(prior,dict) or set(prior)!={'image','hash'} or not boot:
        return False
    try:
        prev=_identity(prior['image'],prior['hash'])
        now=_identity(boot['current']['image'],boot['current']['hash'])
        entries=boot['entries']
        return (prev['image']==prior_image and prev['image']!=now['image']
                and entries=={prev['image']:prev['hash'],now['image']:now['hash']})
    except (KeyError,TypeError,ValueError):
        return False
