"""Shared, side-effect free validation and GPT planning."""
import re
import unicodedata
from pathlib import Path

MIB = 1024**2
CATALOG_COLUMNS = 100
LANGUAGES = ["Deutsch","English","Français","Italiano","Español","Nederlands","Português (Brasil)","日本語"]
LANGUAGE_CODES = ["de", "en_US", "fr", "it", "es", "nl", "pt_BR", "ja"]
REGIONS = {
    "de_DE":"de","de_CH":"ch","de_AT":"at","en_US":"us","en_GB":"gb",
    "fr_FR":"fr","fr_CH":"ch(fr)","it_IT":"it","it_CH":"ch","es_ES":"es",
    "nl_NL":"nl","pt_BR":"br","ja_JP":"jp",
}
LAYOUTS = list(dict.fromkeys(REGIONS.values()))
MEDIA = Path("/run/live/medium")
BASE = Path("/run/live/rootfs/filesystem.squashfs")

def plan(size, tree, version):
    if not re.fullmatch("[0-9]{14}",version) or min(size,tree) <= 0:
        raise ValueError("payload")
    slot = max(4096, (size * 14 + 10*MIB-1)//(10*MIB))
    hashes = max(128, (tree * 14 + 10*MIB-1)//(10*MIB))
    # Min/Max in MiB. The versioned boot entry supplies the root hash.
    return [
        ("esp","TUXOS_ESP",1536,1536),
        ("usr","tuxos-"+version,slot,slot),
        ("usr-verity","verity-"+version,hashes,hashes),
        ("usr","_empty",slot,slot),
        ("usr-verity","_empty",hashes,hashes),
        ("linux-generic","TUXOS_ROOT",8192,32768),
        ("home","TUXOS_HOME",8192,None),
    ]

def minimum(layout):
    return (sum(entry[2] for entry in layout)+16)*MIB

def definitions(layout):
    for i,(kind,label,low,high) in enumerate(layout,10):
        values = dict(Type=kind,Label=label,SizeMinBytes=f"{low}M")
        if high:
            values["SizeMaxBytes"] = f"{high}M"
        if kind=="home":
            values["Weight"]="9000"
        if kind in ("usr","usr-verity"):
            values["NoAuto"]="yes"
        yield f"{i}.conf","[Partition]\n"+"".join(f"{k}={v}\n" for k,v in values.items())

def eligible(disk, limit, busy, allowed_mounts=()):
    if disk["type"]!="disk" or disk["ro"] or disk["size"]<limit:
        return False
    if disk["rm"] and disk["tran"] not in ("usb","mmc"):
        return False
    if disk["tran"] not in (None,"nvme","sata","ata","virtio","pcie","sas","mmc","usb"):
        return False
    if not re.fullmatch(r"/dev/(sd[a-z]+|vd[a-z]+|nvme\d+n\d+|mmcblk\d+)",disk["path"]):
        return False
    allowed = set(allowed_mounts)
    return all(n["type"] in ("disk","part")
               and {point for point in (n.get("mountpoints") or []) if point}.issubset(allowed)
               and not n.get("children") and n["maj:min"] not in busy
               for n in [dict(disk,children=[]),*disk.get("children",[])])

def account_errors(r):
    """One reason per field, shared between the live form and the worker."""
    errors = {}
    for key in ("name", "user", "host", "password"):
        value = r.get(key)
        if not isinstance(value, str) or not value:
            errors[key] = "required"
        elif any(unicodedata.category(c) == "Cc" for c in value):
            errors[key] = "control"
        elif key == "user":
            if not re.fullmatch("[a-z][a-z0-9_-]{0,30}", value):
                errors[key] = "user"
            elif value in {"root", "live", "plasmalogin", "nobody"}:
                errors[key] = "reserved"
        elif key == "host" and not re.fullmatch("[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?", value):
            errors[key] = "host"
        elif key == "name" and (len(value) > 80 or ":" in value or not value.strip()):
            errors[key] = "name"
        elif key == "password":
            if len(value) < 8:
                errors[key] = "short"
            elif len(value.encode()) > 255:
                errors[key] = "long"
            elif len(set(value)) < 5:
                errors[key] = "distinct"
    return errors


def validate(r, zones):
    if isinstance(r,dict) and (type(r.get("language",1)) is not int or r.get("language",1) not in range(8)):
        raise ValueError("language")
    if type(r) is not dict or r.get("erase") is not True:
        raise ValueError("erase")
    if type(r.get("copyWifi", False)) is not bool:
        raise ValueError("copyWifi")
    for k in ("disk","region","layout","zone"):
        if type(r.get(k)) is not str or not r[k] or any(unicodedata.category(c)=="Cc" for c in r[k]):
            raise ValueError(k)
    if r["region"] not in REGIONS or r["layout"] not in LAYOUTS or r["zone"] not in zones:
        raise ValueError("locale")
    errors = account_errors(r)
    if errors:
        raise ValueError(next(iter(errors)))
