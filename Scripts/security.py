"""Audit tracked text, decoded JSON and nested release archives."""

import io
import re
import subprocess
import sys
import zipfile
from pathlib import Path
from profiles import ROOT, read, require, audit, safe

PRIVATE = re.compile(
    r'(?i)(?:api[_-]?key|token|password|serial_number|session_id)\s*[:=]\s*["\']?[\w.-]{5,}|-----BEGIN [A-Z ]*PRIVATE KEY-----|github_pat_[a-z0-9_]{20,}|gh[pousr]_[a-z0-9]{20,}|(?:/Users/|/home/|[A-Z]:[\\/]+Users[\\/])[\w.-]+/|(?:[\da-f]{2}[:-]){5}[\da-f]{2}|\b(?:\d{1,3}\.){3}\d{1,3}\b|[\w.+-]+@[\w.-]+\.\w+'
)
ARCHIVES = (".zip", ".orca_filament", ".orca_printer", ".3mf")


def scan(name, data, depth=0):
    require(depth < 5, "För många arkivnivåer")
    if name.lower().endswith(ARCHIVES):
        with zipfile.ZipFile(io.BytesIO(data)) as z:
            require(
                not z.testzip() and len(set(z.namelist())) == len(z.namelist()),
                "Ogiltigt arkiv",
            )
            for n in z.namelist():
                for part in n.split("/"):
                    safe(part)
                scan(n, z.read(n), depth + 1)
        return
    if name.endswith(".json"):
        obj = read(data)
        if "version" in obj:
            require(
                re.fullmatch(r"(?:\d+(?:\.\d+){2,3})?", obj.pop("version")),
                "Fel version",
            )
        audit(obj)
        return
    text = data.decode("utf-8-sig")
    if name.lower().endswith(".gcode"):
        audit(text)
    for i, line in enumerate(text.splitlines(), 1):
        line = (
            line.replace("git@github.com:", "")
            .replace("02.03.09.00", "")
            .replace("2.3.9.0", "")
            .replace("2.3.4.4", "")
        )
        require(not PRIVATE.search(line), f"Granska {name} rad {i}")


def tracked(root):
    for raw in subprocess.check_output(["git", "ls-files", "-z"], cwd=root).split(
        b"\0"
    ):
        if raw:
            path = root / raw.decode()
            require(
                not path.is_symlink() and not path.name.lower().endswith(ARCHIVES),
                "Otillåten fil i Git",
            )
            scan(path.name, path.read_bytes())


if __name__ == "__main__":
    tracked(ROOT)
    for arg in sys.argv[1:]:
        for path in Path(arg).rglob("*"):
            if path.is_file():
                scan(path.name, path.read_bytes())
    print("Säkerhetskontroll klar")
