"""Stage against origin/main outside the user's checkout."""

import datetime
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from profiles import ROOT, SOURCE, export, write, require
from build import docs, build
from security import tracked, scan

REPO = "ElinThePrincess/3D-Printer_Profiles"


def run(*args, root=ROOT):
    return subprocess.check_output(args, cwd=root, text=True).strip()


def proposal(root, items, refs, delta):
    if not delta:
        return
    major, minor, patch = map(int, (root / "VERSION").read_text().split("."))
    if any(s.startswith("Borttagen") for s in delta):
        major, minor, patch = major + 1, 0, 0
    elif any(s.startswith("Ny ") for s in delta):
        minor, patch = minor + 1, 0
    else:
        patch += 1
    version = f"{major}.{minor}.{patch}"
    for path in (root / SOURCE).glob("*/*.json"):
        if (path.parent.name, path.stem) not in items:
            path.unlink()
    write(root, items, refs)
    (root / "VERSION").write_text(version + "\n")
    log = root / "CHANGELOG.md"
    title, body = log.read_text(encoding="utf8").split("\n", 1)
    log.write_text(
        title
        + "\n\n## "
        + version
        + "\n\n"
        + "".join("- " + d + "\n" for d in delta)
        + body,
        encoding="utf8",
    )
    docs(root, True)
    build(root, root / "dist")
    return version


def main():
    require(
        run("git", "remote", "get-url", "origin")
        in ("https://github.com/" + REPO + ".git", "git@github.com:" + REPO + ".git"),
        "Kontrollera origin",
    )
    run("git", "fetch", "origin", "main")
    with tempfile.TemporaryDirectory() as temp:
        base = Path(temp) / "review"
        run("git", "worktree", "add", "--detach", str(base), "origin/main")
        try:
            require(
                (base / "Dependencies.json").is_file(),
                "Vänta tills grundförslaget finns på main.",
            )
            items, refs, delta = export(base=base)
            version = proposal(base, items, refs, delta)
            if not version:
                return
            branch = (
                "profiles/v"
                + version
                + "-"
                + datetime.datetime.now().strftime("%Y%m%d%H%M%S")
            )
            title = "Uppdatera U1-profiler till " + version
            run(
                "git",
                "add",
                "Profiles",
                "Dependencies.json",
                "README.md",
                "CHANGELOG.md",
                "VERSION",
                root=base,
            )
            tracked(base)
            for path in (base / "dist").iterdir():
                scan(path.name, path.read_bytes())
            print(run("git", "diff", "--cached", "--stat", root=base))
            print(title, branch)
            print(
                "Granska fullständig diff i nästa steg. Tryck q för att lämna visningen."
            )
            subprocess.run(["git", "diff", "--cached"], cwd=base, check=True)
            if input("Skriv JA för commit, push och pull request: ").strip() != "JA":
                return
            run("git", "switch", "-c", branch, root=base)
            run("git", "commit", "-m", title, root=base)
            run("git", "push", "-u", "origin", branch, root=base)
            url = (
                "https://github.com/" + REPO + "/compare/main..." + branch + "?expand=1"
            )
            print(url)
            if shutil.which("gh"):
                print(
                    run(
                        "gh",
                        "pr",
                        "create",
                        "--repo",
                        REPO,
                        "--base",
                        "main",
                        "--head",
                        branch,
                        "--title",
                        title,
                        "--body",
                        "\n".join(delta),
                        root=base,
                    )
                )
            else:
                print("GitHub CLI saknas. Bekräfta Create pull request i webbläsaren.")
                subprocess.run(["open", url], check=True)
        finally:
            run("git", "worktree", "remove", "--force", str(base))


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        sys.exit("Uppdatering avbruten: " + str(e))
