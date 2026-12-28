"""Snapmaker U1. Only saved profile JSON is eligible for publication."""

import argparse
import hashlib
import io
import json
import re
import sys
import tempfile
import zipfile
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = Path("Profiles/Snapmaker-U1")
HOME = Path.home()
CONFIG = HOME / "Library/Application Support/Snapmaker_Orca"
EXPORT = HOME / "Mac Documents/3D-Print Profiles"
KINDS = ("Printer", "Filament", "Process")
IDS = dict(
    Printer="printer_settings_id",
    Process="print_settings_id",
    Filament="filament_settings_id",
)
SENSITIVE = re.compile(
    r"(?i)(?:/users/|/home/|[a-z]:[\\/]+users[\\/]|https?://|\b(?:\d{1,3}\.){3}\d{1,3}\b"
    r"|(?:[\da-f]{2}[:-]){5}[\da-f]{2}|\b[\da-f]{1,4}::[\da-f:]+|[\w.+-]+@[\w.-]+\.\w+"
    r"|gh[pousr]_|github_pat_|bearer\s+|private key|password|passwd|api[_ -]?key|access[_ -]?token"
    r"|\b(?:[a-f0-9]{1,4}:){7}[a-f0-9]{1,4}\b|(?:[a-z0-9_-]+\.)+local\b|(?:access|auth|refresh)[_-]?token|session[_ -]?(?:id|key|token)|serial[_ -]?(?:number|no)|wifi|ssid|spoolman\.local|homeassistant\.local)"
)


def require(ok, message):
    if not ok:
        raise ValueError(message)


def encode(data):
    return (
        json.dumps(data, sort_keys=True, indent=2, ensure_ascii=False, allow_nan=False)
        + "\n"
    ).encode()


def digest(data):
    return hashlib.sha256(data).hexdigest()


def unique(pairs):
    require(len(dict(pairs)) == len(pairs), "Dubbel JSON-nyckel")
    return dict(pairs)


def read(raw):
    obj = json.loads(raw, object_pairs_hook=unique)
    encode(obj)
    return obj


def safe(name):
    require(
        isinstance(name, str)
        and name
        and name == name.strip()
        and not re.search(r'[<>:"/\\|?*\x00-\x1f]|\.$', name)
        and not re.match(r"(?i)^(con|prn|aux|nul|com\d|lpt\d)(\.|$)", name),
        "Ogiltigt filnamn",
    )
    require(not SENSITIVE.search(name), "Privat uppgift i namn")
    return name


def audit(obj):
    if isinstance(obj, dict):
        for k, v in obj.items():
            if v and re.search(
                r"(?i)^(?:print_host|printhost_apikey|token|secret|serial|session|user_id|device_id|post_process|account|mac_address|ip_address)$",
                k,
            ):
                raise ValueError("Privat fält eller efterbearbetning")
            audit(k)
            audit(v)
    elif isinstance(obj, list):
        for item in obj:
            audit(item)
    elif isinstance(obj, str):
        # Orca stores its four-component profile version separately.
        require(
            not SENSITIVE.search(obj), "Möjlig privat uppgift i profil eller G-code"
        )


def check(kind, obj):
    safe(obj["name"])
    require(re.fullmatch(r"\d+(?:\.\d+){2,3}", obj["version"]), "Fel profilversion")
    audit({k: v for k, v in obj.items() if k != "version"})
    require(
        obj["from"] != "User" or obj[IDS[kind]] in (obj["name"], [obj["name"]]),
        "ID matchar inte profilnamn",
    )
    require(
        obj.get(IDS[kind]) and isinstance(obj.get("inherits"), str),
        "ID eller arv saknas",
    )
    require(obj.get("from") in ("User", "System"), "Okänd profilkälla")
    if not obj["inherits"]:
        for key in dict(
            Printer=[
                "nozzle_diameter",
                "machine_start_gcode",
                "machine_end_gcode",
                "printer_model",
            ],
            Process=["layer_height"],
            Filament=["filament_type", "nozzle_temperature"],
        )[kind]:
            require(obj.get(key), "Ofullständig profil, saknar " + key)


def add(items, kind, obj):
    check(kind, obj)
    name = obj["name"]
    require(
        name.casefold() not in {n.casefold() for k, n in items if k == kind},
        "Dubblett " + name,
    )
    items[kind, name] = obj


def catalogue(system):
    index = {}
    for kind, folder in zip(KINDS, ("machine", "filament", "process")):
        for p in sorted((system / folder).rglob("*.json")):
            o = read(p.read_bytes())
            if not isinstance(o, dict) or not o.get("name"):
                continue
            index[kind, o["name"]] = o
            for alias in o.get("renamed_from", "").split(";"):
                if alias:
                    index.setdefault((kind, alias), o)
    return index


def dependencies(items, system):
    refs = {}

    def record(kind, name, seen=()):
        if not name:
            return
        require(name not in seen, "Cirkulärt arv " + name)
        obj = items.get((kind, name))
        if obj is None or obj["from"] == "System":
            require((kind, name) in system, "Okänt systemberoende " + name)
            obj = system[kind, name]
            refs.setdefault(kind, {})[name] = {
                k: obj[k]
                for k in ("name", "inherits", "compatible_printers", "nozzle_diameter")
                if k in obj
            }
        record(kind, obj.get("inherits"), seen + (name,))

    for (kind, name), obj in items.items():
        record(kind, name)
        if kind == "Printer":
            record("Process", obj.get("default_print_profile"))
            for f in obj.get("default_filament_profile", []):
                record("Filament", f)
    audit(refs)
    return refs


def targets(items, refs):
    printers = {n for k, n in items if k == "Printer"}
    require(printers, "Inga U1-skrivare")
    result = {}
    for (kind, name), obj in items.items():
        seen = set()
        current = name
        merged = {}
        while current:
            require(current not in seen, "Cirkulärt arv")
            seen.add(current)
            parent = items.get((kind, current), refs.get(kind, {}).get(current))
            require(parent, "Saknat beroende " + current)
            merged = {**parent, **merged}
            current = parent.get("inherits")
        if kind == "Printer":
            dia = merged["nozzle_diameter"]
            require(
                isinstance(dia, list) and dia and all(float(x) > 0 for x in dia),
                "Fel munstycke",
            )
            if obj["from"] == "System":
                base = refs["Printer"][name]
                require(
                    base["nozzle_diameter"] == dia
                    and obj["printer_model"] == "Snapmaker U1",
                    "Fel U1-variant",
                )
            group = [name]
        else:
            group = merged.get("compatible_printers")
            base = (
                refs.get(kind, {})
                .get(obj.get("inherits"), {})
                .get("compatible_printers")
            )
            require(
                not base or (group and set(group).issubset(base)),
                "Avvikande kompatibilitet " + name,
            )
            require(
                isinstance(group, list) and printers.intersection(group),
                "Kontrollera kompatibilitet för " + name,
            )
            require(
                not merged.get("compatible_printers_condition"),
                "Villkor behöver manuell granskning för " + name,
            )
        result[kind, name] = sorted(printers.intersection(group))
    return result


def snapshot(obj):
    if obj["from"] != "System":
        return obj
    return {
        **{
            k: obj[k]
            for k in (
                "name",
                "printer_model",
                "printer_settings_id",
                "version",
                "nozzle_diameter",
                "from",
                "inherits",
                "default_print_profile",
                "default_filament_profile",
            )
        },
        "sha256": digest(encode(obj)),
    }


def collect(config, folder, cache):
    user = config / "user/default"
    require(user.is_dir(), "Ingen lokal standardprofil. Kontrollera Orcas datamapp.")
    system = catalogue(config / "system/Snapmaker")
    items = {}
    manual = folder / "Printer Config Bundle"
    sources = (
        [manual]
        if any(manual.glob("Snapmaker U1 (*.orca_printer"))
        else sorted(folder.glob("Export */Printer Config Bundle"), reverse=True)
        + [cache]
    )
    library = read((config / "system/Snapmaker.json").read_bytes())["version"]
    found = set()
    for source in sources:
        for path in sorted(source.glob("Snapmaker U1 (*.orca_printer")):
            if path.stem in found:
                continue
            with zipfile.ZipFile(path) as z:
                require(not z.testzip(), "Skadat skrivarpaket")
                meta = read(z.read("bundle_structure.json"))
                obj = read(z.read(meta["printer_config"][0]))
            require(
                path.stem == obj["name"] == meta["printer_preset_name"]
                and obj["from"] == "System",
                "Fel systempaket",
            )
            if source != manual:
                print("RESERV – fullständig export", obj["version"], path.name)
            else:
                print("Manuell skrivarprofil", path.name)
            require(
                tuple(map(int, library.split(".")))
                == tuple(map(int, obj["version"].split("."))),
                "Profilbiblioteket har bytt version. Gör ny manuell U1-export.",
            )
            # Resolve system inheritance before comparing with the flattened export.
            live = {}
            seen = set()
            parent = path.stem
            while parent:
                require(parent not in seen, "Cirkulärt skrivararv")
                seen.add(parent)
                row = system["Printer", parent]
                live = {**row, **live}
                parent = row.get("inherits")
            metadata = {
                "from",
                "version",
                "inherits",
                "type",
                "setting_id",
                "instantiation",
                "bed_texture",
                "bed_model",
            }
            for key in live.keys() - metadata:
                value = live[key]
                if isinstance(value, str):
                    value = value.replace("\\n", "\n").replace('\\"', '"')
                require(
                    key in obj and obj[key] == value,
                    "Systemprofil ändrad ("
                    + key
                    + "). Exportera nytt Printer Config Bundle för "
                    + path.stem,
                )
            add(items, "Printer", obj)
            found.add(path.stem)
    require(found, "Exportera U1 från Orca till Printer Config Bundle först.")
    for kind, sub in zip(KINDS, ("machine", "filament", "process")):
        for path in sorted((user / sub).rglob("*.json")):
            obj = read(path.read_bytes())
            if kind == "Printer" and "Snapmaker U1" not in str(
                [obj.get("printer_model"), obj.get("inherits"), obj["name"]]
            ):
                continue
            require(obj["from"] == "User", "Okänd användarprofil")
            add(items, kind, obj)
    refs = dependencies(items, system)
    targets(items, refs)
    return items, refs


def write(root, items, refs):
    for (kind, name), obj in items.items():
        path = root / SOURCE / kind / (safe(name) + ".json")
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(encode(snapshot(obj)))
    (root / "Dependencies.json").write_bytes(encode(refs))


def load(root):
    items = {}
    refs = read((root / "Dependencies.json").read_bytes())
    audit(refs)
    for path in sorted((root / SOURCE).rglob("*.json")):
        kind = path.parent.name
        obj = read(path.read_bytes())
        require(path.stem == obj["name"] and kind in KINDS, "Fel namn eller kategori")
        if obj["from"] == "System":
            require(
                kind == "Printer" and re.fullmatch("[a-f0-9]{64}", obj["sha256"]),
                "Systemfil utan referens",
            )
            require(snapshot(obj).keys() == obj.keys(), "Oväntade systemfält")
            for n in obj["default_filament_profile"]:
                require(
                    n in refs["Filament"] or ("Filament", n) in items,
                    "Okänt standardfilament",
                )
            require(
                obj["default_print_profile"] in refs["Process"], "Okänd standardprocess"
            )
            audit({k: v for k, v in obj.items() if k != "version"})
            safe(path.stem)
            require(
                re.fullmatch(r"\d+(?:\.\d+){2,3}", obj["version"]), "Fel profilversion"
            )
            require(
                path.stem.casefold()
                not in {n.casefold() for k, n in items if k == kind},
                "Dubbel skrivare",
            )
            items[kind, path.stem] = obj
        else:
            add(items, kind, obj)
    for kind, rows in refs.items():
        for name in rows:
            seen = set()
            while name:
                require(name in rows and name not in seen, "Fel i systemarv " + name)
                seen.add(name)
                name = rows[name].get("inherits")
    targets(items, refs)
    return items, refs


def changes(old, new):
    return [
        ("Ny" if key not in old else "Borttagen" if key not in new else "Ändrad")
        + " "
        + key[0]
        + " "
        + key[1]
        for key in sorted(old.keys() | new.keys())
        if old.get(key) != new.get(key)
    ]


def archive(entries):
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        for key, data in sorted(entries.items()):
            for part in key.split("/"):
                safe(part)
            z.writestr(zipfile.ZipInfo(key), data, compress_type=zipfile.ZIP_DEFLATED)
    with zipfile.ZipFile(buf) as z:
        require(
            not z.testzip() and all(z.read(k) == v for k, v in entries.items()),
            "Arkivfel",
        )
    return buf.getvalue()


def packages(items, refs):
    links = targets(items, refs)
    out = {}
    groups = {}

    def bundle(folder, name, ext, kind, files, **fields):
        meta = dict(
            bundle_id="offline_"
            + name
            + "_"
            + digest(encode({k: digest(v) for k, v in files.items()}))[:14],
            bundle_type=kind + " config bundle",
            version="",
            **fields
        )
        out[folder + "/" + safe(name) + ext] = archive(
            {**files, "bundle_structure.json": encode(meta)}
        )

    available = {k: v for k, v in items.items() if "sha256" not in v}
    for kind in KINDS:
        files = {n + ".json": encode(o) for (k, n), o in available.items() if k == kind}
        if files:
            label = kind + " Presets"
            out[label + "/" + label + ".zip"] = archive(files)
    for (kind, name), obj in sorted(available.items()):
        if kind == "Printer":
            key = "printer/" + name + ".json"
            files = {
                k.lower() + "/" + n + ".json": encode(v)
                for (k, n), v in available.items()
                if k != "Printer" and name in links[k, n]
            }
            bundle(
                "Printer Config Bundle",
                name,
                ".orca_printer",
                "printer",
                {key: encode(obj), **files},
                printer_config=[key],
                printer_preset_name=name,
                filament_config=sorted(k for k in files if k.startswith("filament/")),
                process_config=sorted(k for k in files if k.startswith("process/")),
            )
        if kind == "Filament":
            label, _, suffix = name.partition(" @")
            vendor = safe(suffix.split()[0] if suffix else "Snapmaker")
            groups.setdefault(label, {}).setdefault(vendor, {})[
                vendor + "/" + name + ".json"
            ] = encode(obj)
    for label, vendors in groups.items():
        bundle(
            "Filament Bundle",
            label,
            ".orca_filament",
            "filament",
            {k: v for files in vendors.values() for k, v in files.items()},
            filament_name=label,
            printer_vendor=[
                dict(vendor=v, filament_path=sorted(files))
                for v, files in sorted(vendors.items())
            ],
        )
    return out


def export(config=CONFIG, folder=EXPORT, base=ROOT):
    items, refs = collect(config, folder, ROOT / ".local/reserve")
    public = {k: snapshot(v) for k, v in items.items()}
    old, previous = load(base)
    delta = changes(old, public)
    if refs != previous:
        delta.append("Ändrade systemberoenden")
    files = packages(items, refs)
    folder.mkdir(parents=True, exist_ok=True)
    dest = folder / datetime.now().strftime("Export %Y-%m-%d %H-%M-%S-%f")
    with tempfile.TemporaryDirectory(dir=folder) as tmp:
        for name, data in files.items():
            path = Path(tmp) / "result" / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
            require(path.read_bytes() == data, "Skrivfel")
        (Path(tmp) / "result").rename(dest)
    print(len(items), "profiler,", len(files), "paket i", dest)
    print("\n".join(delta) or "Inga profiländringar.")
    return items, refs, delta


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", type=Path, default=CONFIG)
    parser.add_argument("--out", type=Path, default=EXPORT)
    try:
        args = parser.parse_args()
        export(args.config, args.out)
    except Exception as e:
        sys.exit("Export avbruten: " + str(e))
