import copy
import shutil
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "Scripts"))
import profiles as p
from build import build
from admin import proposal
from Install.install import prepare, restore, read_bundle, FOLDERS
from security import scan


class Tests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.config = self.root / "config"
        self.user = self.config / "user/default"
        self.user.mkdir(parents=True)
        self.out = self.root / "imports"
        self.release = self.root / "release"
        self.items, self.refs = p.load(p.ROOT)

    def test_isolated_export(self):
        # Synthetic full machine in an isolated library, with no external bundles.
        system = self.config / "system"
        name = "Snapmaker U1 (0.4 nozzle)"
        obj = dict(
            name=name,
            printer_settings_id=name,
            version="1.0.0",
            inherits="",
            printer_model="Snapmaker U1",
            nozzle_diameter=["0.4"],
            machine_start_gcode="G28",
            machine_end_gcode="M400",
        )
        obj["from"] = "System"
        path = system / "Snapmaker/machine/test.json"
        path.parent.mkdir(parents=True)
        path.write_bytes(p.encode(obj))
        (system / "Snapmaker.json").write_bytes(p.encode({"version": obj["version"]}))
        model = {("Printer", name): obj}
        refs = p.dependencies(model, p.catalogue(system / "Snapmaker"))
        cache = self.root / "reserve"
        cache.mkdir()
        for key, data in p.packages(model, refs).items():
            if key.endswith(".orca_printer"):
                (cache / Path(key).name).write_bytes(data)
        with self.assertRaises(ValueError):
            p.collect(self.config, self.out, self.root / "empty")
        first, refs = p.collect(self.config, self.out, cache)
        self.assertEqual(first, model)
        profile = self.user / "process/new.json"
        profile.parent.mkdir()
        profile.write_bytes(
            p.encode(
                {
                    "name": "test",
                    "print_settings_id": "test",
                    "version": "1.0.0",
                    "from": "User",
                    "inherits": "",
                    "compatible_printers": [name],
                    "layer_height": "0.2",
                }
            )
        )
        second, refs = p.collect(self.config, self.out, cache)
        self.assertEqual(p.changes(first, second), ["Ny Process test"])
        self.assertEqual(p.changes(second, first), ["Borttagen Process test"])
        self.assertEqual(p.packages(second, refs), p.packages(second, refs))
        profile.unlink()
        self.assertEqual(p.collect(self.config, self.out, cache)[0], first)

    def test_validation(self):
        with self.assertRaises(ValueError):
            p.read(b'{"a":1,"a":2}')
        with self.assertRaises(ValueError):
            p.safe("../bad")
        with self.assertRaises(ValueError):
            scan("test.zip", p.archive({"test.gcode": b"; pass" + b"word=unsafe"}))
        for key in ("inherits", "compatible_printers"):
            broken = copy.deepcopy(self.items)
            current = next(v for (k, n), v in broken.items() if k == "Process")
            current[key] = "unknown" if key == "inherits" else ["unknown"]
            with self.assertRaises(ValueError):
                p.targets(broken, self.refs)

    def test_update(self):
        build(p.ROOT, self.release)

        def run(dry=False, update=False):
            return prepare(
                self.config, self.out, self.release, list(FOLDERS), dry, update
            )

        run(True)
        self.assertFalse(self.out.exists())
        initial = run()
        self.assertFalse(list(self.user.rglob("*.json")))
        for path in initial.glob("Import-*.zip"):
            folder = self.user / FOLDERS[path.stem.split("-")[1]]
            with zipfile.ZipFile(path) as z:
                z.extractall(folder)
        self.assertIsNone(run(update=True))
        base = self.root / "checkout"
        for name in ("Profiles", "Scripts"):
            shutil.copytree(p.ROOT / name, base / name)
        for name in (
            "VERSION",
            "README.md",
            "CHANGELOG.md",
            "LICENSE",
            "Dependencies.json",
        ):
            shutil.copy(p.ROOT / name, base)
        self.assertIsNone(proposal(base, self.items, self.refs, []))
        changed = copy.deepcopy(self.items)
        for (k, n), v in changed.items():
            if k == "Process":
                v["notes"] = "test"
        proposal(base, changed, self.refs, p.changes(self.items, changed))
        self.release = base / "dist"
        a, b = sorted(self.user.glob("process/*.json"))[:2]
        raw = a.read_bytes()
        b.write_bytes(p.encode({**p.read(b.read_bytes()), "notes": "local"}))
        before = b.read_bytes()
        dest = run(update=True)
        backup = dest / "Backup-Process.zip"
        with zipfile.ZipFile(backup) as z:
            self.assertEqual(z.namelist(), [a.name])
            self.assertEqual(z.read(a.name), raw)
        self.assertEqual(before, b.read_bytes())
        recovered = restore(self.config, self.out, dest, False)
        self.assertEqual(
            (recovered / "Restore-Process.zip").read_bytes(), backup.read_bytes()
        )
        (self.release / "U1-Profiles.zip").write_bytes(b"broken")
        with self.assertRaises(ValueError):
            read_bundle(self.release)

    def test_launchers(self):
        build(p.ROOT, self.release)
        args = [
            "--config",
            str(self.config),
            "--out",
            str(self.out),
            "--source",
            str(self.release),
            "--categories",
            "Filament",
            "--dry-run",
        ]
        if shutil.which("zsh"):
            for f in (
                self.release / "Install.command",
                p.ROOT / "Scripts/Install/macOS/Install.command",
            ):
                subprocess.run(["zsh", str(f), *args], check=True)
        if shutil.which("pwsh"):
            for f in (
                self.release / "Install.ps1",
                p.ROOT / "Scripts/Install/Windows/Install.ps1",
            ):
                subprocess.run(
                    ["pwsh", "-NoProfile", "-File", str(f), *args], check=True
                )
        self.assertFalse(self.out.exists())
        prepare(self.config, self.out, self.release, ["Filament"], False, False)
        manifests = list(self.out.glob("*/manifest.json"))
        if shutil.which("zsh"):
            for f in (
                self.release / "Update.command",
                p.ROOT / "Scripts/Update/Update.command",
            ):
                subprocess.run(["zsh", str(f), *args], check=True)
        if shutil.which("pwsh"):
            for f in (
                self.release / "Update.ps1",
                p.ROOT / "Scripts/Update/Update.ps1",
            ):
                subprocess.run(
                    ["pwsh", "-NoProfile", "-File", str(f), *args], check=True
                )
        self.assertEqual(list(self.out.glob("*/manifest.json")), manifests)
