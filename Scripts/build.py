"""Generate reproducible release assets from reviewed sources."""

import re
import sys
from profiles import ROOT, load, targets, packages, encode, archive, digest, require


def table(items, refs):
    links = targets(items, refs)
    rows = ["| Typ | Profil | mm | Ärver från |", "|---|---|---|---|"]
    for (kind, name), obj in sorted(items.items()):
        diameters = sorted(
            {
                d
                for p in links[kind, name]
                for d in items["Printer", p]["nozzle_diameter"]
            }
        )
        rows.append(
            f"| {kind} | {name} | {', '.join(diameters)} | {obj['inherits'] or ('System' if obj['from']=='System' else 'Fristående')} |"
        )
    return "\n".join(rows)


def docs(root, update=False):
    items, refs = load(root)
    path = root / "README.md"
    raw = path.read_text(encoding="utf8")
    version = (root / "VERSION").read_text().strip()
    require(
        re.fullmatch(r"(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)", version),
        "Ogiltig version",
    )
    block = (
        "<!-- profiles -->\n\n**Profilversion "
        + version
        + "**\n\n"
        + table(items, refs)
        + "\n\n<!-- end -->"
    )
    require(
        raw.count("<!-- profiles -->") == raw.count("<!-- end -->") == 1,
        "Tabellmarkering saknas",
    )
    new = re.sub("<!-- profiles -->.*?<!-- end -->", lambda _: block, raw, flags=re.S)
    if update:
        path.write_text(new, encoding="utf8")
    else:
        require(raw == new, "Uppdatera README med python3 Scripts/build.py --docs")
    return version


def installers(root):
    code = (root / "Scripts/Install/install.py").read_text(encoding="utf8")
    assets = {}
    for mode in ("Install", "Update"):
        option = "--update " if mode == "Update" else ""
        shell = """#!/bin/zsh
set -eu
export PATH="/opt/homebrew/bin:/usr/local/bin:$PATH"
tmp=$(mktemp -d)
trap 'rm -f "$tmp/install.py"; rmdir "$tmp"' EXIT
cat > "$tmp/install.py" <<'PYTHON'
""" + code + '\nPYTHON\npython3 "$tmp/install.py" ' + option + '"$@"\n'
        ps = (
            """$ErrorActionPreference = 'Stop'
$scriptPath = [System.IO.Path]::GetTempFileName()
try {
$code = @'
"""
            + code
            + """
'@
[System.IO.File]::WriteAllText($scriptPath, $code, [System.Text.UTF8Encoding]::new($false))
if (Get-Command py -ErrorAction SilentlyContinue) { $runner = 'py' } else { $runner = 'python' }
& $runner $scriptPath """
            + option
            + """@args
$rc = $LASTEXITCODE
} finally {
Remove-Item -LiteralPath $scriptPath
}
exit $rc
"""
        )
        assets[mode + ".command"] = shell.encode()
        assets[mode + ".ps1"] = ps.encode("utf-8-sig")
    return assets


def build(root, dest):
    version = docs(root)
    items, refs = load(root)
    assets = installers(root)
    full = {"VERSION": (version + "\n").encode(), "Dependencies.json": encode(refs)}
    for path in ("README.md", "CHANGELOG.md", "LICENSE"):
        full[path] = (root / path).read_bytes()
    assets["CHANGELOG.md"] = full["CHANGELOG.md"]
    for (kind, name), obj in items.items():
        key = "References" if obj["from"] == "System" else "Profiles/" + kind
        full[key + "/" + name + ".json"] = encode(obj)
    for path, data in packages(items, refs).items():
        full["Bundles/" + path] = data
        filename = re.sub("[^a-zA-Z0-9._-]+", "-", path.split("/")[-1])
        require(filename not in assets, "Krock mellan paketnamn")
        assets[filename] = data
    assets["U1-Profiles.zip"] = archive(full)
    assets["SHA256SUMS"] = "".join(
        digest(v) + "  " + k + "\n" for k, v in sorted(assets.items())
    ).encode()
    dest.mkdir(parents=True, exist_ok=True)
    require(not any(dest.iterdir()), "Välj en tom byggmapp")
    for name, data in assets.items():
        path = dest / name
        path.write_bytes(data)
        if name.endswith(".command"):
            path.chmod(0o755)
    print(version, len(assets), "releasefiler")


if __name__ == "__main__":
    if "--docs" in sys.argv:
        docs(ROOT, True)
    else:
        build(ROOT, ROOT / "dist")
