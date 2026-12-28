"""Prepare verified imports. Never write into Snapmaker Orca."""

import argparse
import hashlib
import io
import json
import os
import plistlib
import re
import subprocess
import sys
import zipfile
from datetime import datetime
from pathlib import Path

RELEASE = (
    "https://github.com/ElinThePrincess/3D-Printer_Profiles/releases/latest/download/"
)
FOLDERS = {"Printer": "machine", "Filament": "filament", "Process": "process"}
HOME = Path.home()


def detect():
    if os.name == "nt":
        root = Path(os.environ["APPDATA"]) / "Snapmaker_Orca"
        version = subprocess.run(
            [
                "powershell.exe",
                "-NoProfile",
                "-Command",
                "Get-ItemProperty 'HKLM:\\Software\\Microsoft\\Windows\\CurrentVersion\\Uninstall\\*','HKCU:\\Software\\Microsoft\\Windows\\CurrentVersion\\Uninstall\\*' -ErrorAction SilentlyContinue | Where-Object DisplayName -Match 'Snapmaker[ _]Orca' | Select-Object -First 1 -ExpandProperty DisplayVersion",
            ],
            capture_output=True,
            text=True,
        ).stdout.strip()
    else:
        root = HOME / "Library/Application Support/Snapmaker_Orca"
        version = ""
        for folder in (Path("/Applications"), HOME / "Applications"):
            for path in folder.glob("Snapmaker*Orca.app/Contents/Info.plist"):
                version = plistlib.loads(path.read_bytes()).get(
                    "CFBundleShortVersionString"
                )
    return root, version or "okänd"


def sha(data):
    return hashlib.sha256(data).hexdigest()


def fingerprint(raw):
    return sha(
        json.dumps(
            json.loads(raw), sort_keys=True, ensure_ascii=False, allow_nan=False
        ).encode()
    )


def read_bundle(source):
    def fetch(name):
        if source:
            return (source / name).read_bytes()
        return subprocess.check_output(
            [
                "curl.exe" if os.name == "nt" else "curl",
                "-q",
                "--proto",
                "=https",
                "--proto-redir",
                "=https",
                "-fsSL",
                "--max-time",
                "90",
                RELEASE + name,
            ]
        )

    name = "U1-Profiles.zip"
    sums = fetch("SHA256SUMS").decode().splitlines()
    data = fetch(name)
    if sha(data) + "  " + name not in sums:
        raise ValueError("Fel SHA-256. Kontrollera källan.")
    files = {}
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        if sum(i.file_size for i in archive.infolist()) > 64000000 or len(
            set(archive.namelist())
        ) != len(archive.namelist()):
            raise ValueError("För stort eller dubblerat arkiv")
        version = archive.read("VERSION").decode().strip()
        if not re.fullmatch(r"\d+\.\d+\.\d+", version):
            raise ValueError("Fel versionsnummer")
        for path in archive.namelist():
            if not path.startswith("Profiles/"):
                continue
            _, kind, filename = path.split("/")
            raw = archive.read(path)
            name = json.loads(raw)["name"]
            if (
                kind not in FOLDERS
                or name + ".json" != filename
                or re.search(r'[\\/:*?"<>|\x00-\x1f]', name)
                or name in (".", "..", "")
            ):
                raise ValueError("Ogiltig profil")
            files[kind, name] = raw
    return version, files


def local_profiles(config):
    root = config / "user/default"
    if not root.is_dir():
        raise ValueError("Öppna först Orca och välj U1. Kontrollera --config.")
    local = {}
    for kind, sub in FOLDERS.items():
        for path in (root / sub).rglob("*.json"):
            raw = path.read_bytes()
            key = kind, json.loads(raw)["name"].casefold()
            if key in local:
                raise ValueError("Flera lokala profiler med samma namn")
            local[key] = raw
    return local


def save_zip(path, files):
    with zipfile.ZipFile(path, "x", zipfile.ZIP_DEFLATED) as z:
        for name, raw in files.items():
            z.writestr(name + ".json", raw)
    with zipfile.ZipFile(path) as z:
        if z.testzip() or any(z.read(n + ".json") != v for n, v in files.items()):
            raise ValueError("Fel vid skrivning av " + str(path))


def prepare(config, out, source, categories, dry, update):
    if out.resolve().is_relative_to(config.resolve()):
        raise ValueError("Välj en separat målmapp")
    version, files = read_bundle(source)
    local = local_profiles(config)
    history = sorted(out.glob("*/manifest.json"), reverse=True)
    records = [json.loads(path.read_bytes()) for path in history]
    before = {}
    for record in reversed(records):
        for kind, values in record["profiles"].items():
            for n, h in values.items():
                before[kind, n] = h
    known = {
        key
        for key, h in before.items()
        if key in files
        and h == fingerprint(local.get((key[0], key[1].casefold()), b"{}"))
    }
    print(
        "Senast förberedd:",
        records[0]["version"] if records else "ingen",
        "| Release:",
        version,
    )
    print("Lokalt verifierade mot tidigare import:", len(known), "av", len(before))
    if update and not records:
        raise ValueError("Ingen tidigare importhistorik. Kör Install först.")
    selected = {}
    backups = {}
    manifest = {}
    for (kind, name), raw in sorted(files.items()):
        if kind not in categories:
            continue
        key = kind, name
        existing = local.get((kind, name.casefold()))
        if existing and fingerprint(existing) == fingerprint(raw):
            print("Redan identisk:", name)
        elif existing and key not in known:
            print("Skyddad lokal ändring eller namnkonflikt:", name)
            continue
        elif update and not existing and key in before:
            print("Lokalt borttagen, hoppas över:", name)
            continue
        else:
            print("Ändrad:" if existing else "Ny:", name)
            selected.setdefault(kind, {})[name] = raw
            if existing:
                backups.setdefault(kind, {})[name] = existing
        manifest.setdefault(kind, {})[name] = fingerprint(raw)
    for k, n in before.keys() - files.keys():
        if k in categories:
            print("Utgått, lämnas lokalt:", n)
    if "Printer" in categories:
        print("Aktivera U1-systemprofilerna i skrivarvalet i Orca.")
    if (
        dry
        or not manifest
        or (
            not selected
            and all(
                before.get((k, n)) == h
                for k, v in manifest.items()
                for n, h in v.items()
            )
        )
    ):
        print("Inga filer skrivna.")
        return
    dest = out / datetime.now().strftime("%Y%m%d-%H%M%S-%f")
    dest.mkdir(parents=True, mode=0o700)
    for kind, entries in backups.items():
        save_zip(dest / ("Backup-" + kind + ".zip"), entries)
    for kind, entries in selected.items():
        save_zip(dest / ("Import-" + kind + ".zip"), entries)
    (dest / "manifest.json").write_text(
        json.dumps(dict(version=version, profiles=manifest)), encoding="utf8"
    )
    print(dest)
    print(
        "I Orca: File > Import > Import Configs. Välj endast Import-*.zip. Kontrollera namn före ersättning."
    )
    return dest


def restore(config, out, folder, dry):
    if out.resolve().is_relative_to(config.resolve()):
        raise ValueError("Välj en separat målmapp")
    files = {}
    for kind in FOLDERS:
        path = folder / ("Backup-" + kind + ".zip")
        if path.is_file():
            with zipfile.ZipFile(path) as z:
                if z.testzip():
                    raise ValueError("Skadad säkerhetskopia")
                for name in z.namelist():
                    if (
                        re.search(r"[/\\:]", name)
                        or json.loads(z.read(name))["name"] + ".json" != name
                    ):
                        raise ValueError("Felaktig säkerhetskopia")
                    print("Återställ via Orca:", name)
            files[kind] = path.read_bytes()
    if not files:
        raise ValueError("Inga ersatta profiler i denna mapp")
    if not dry:
        dest = out / datetime.now().strftime("Restore-%Y%m%d-%H%M%S-%f")
        dest.mkdir(parents=True)
        for kind, data in files.items():
            (dest / ("Restore-" + kind + ".zip")).write_bytes(data)
        print("Importera Restore-*.zip via Orca i", dest)
        return dest


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="replace")
    config, installed = detect()
    print("Snapmaker Orca", installed)
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", type=Path, default=config)
    parser.add_argument("--out", type=Path, default=HOME / "Snapmaker-U1-Imports")
    parser.add_argument("--source", type=Path)
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--update", action="store_true")
    parser.add_argument("--restore", type=Path)
    parser.add_argument("--categories", nargs="+", choices=list(FOLDERS) + ["All"])
    a = parser.parse_args()
    if a.restore:
        return restore(a.config, a.out, a.restore, a.dry_run)
    categories = (
        a.categories
        or input("Printer Filament Process (Enter för alla): ").split()
        or ["All"]
    )
    if "All" in categories:
        categories = list(FOLDERS)
    if not set(categories) <= FOLDERS.keys():
        raise ValueError("Kontrollera kategorinamnen")
    prepare(a.config, a.out, a.source, categories, a.dry_run, a.update)


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        sys.exit("Avbrutet. Kontrollera release, mappar och Python 3.9+. " + str(e))
