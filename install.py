"""Install a self-contained CI profile into an existing task checkout."""

import argparse
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent
PROFILES = ("web", "node", "desktop", "ios", "custom")
SHARED = (".ci/policy.py", ".ci/revert.py", ".ci/README.md", ".ci/AGENTS.md",
          ".ci/MIGRATION.md",
          ".ci/rulesets/dev.json", ".ci/rulesets/main.json")
WORKFLOWS = ".github/workflows"


def render(profile):
    source = ROOT / "profiles" / profile
    files = {path: (ROOT / path).read_bytes() for path in SHARED}
    ci = (ROOT / WORKFLOWS / "ci.yml").read_bytes()
    if profile == "web":
        ci += b"\n" + (source / "publish.job").read_bytes()
        files[f"{WORKFLOWS}/pages.yml"] = (source / "pages.yml").read_bytes()
    files[f"{WORKFLOWS}/ci.yml"] = ci
    files[f"{WORKFLOWS}/checks.yml"] = (source / "checks.yml").read_bytes()
    return files


def install(target, profile):
    target = target.resolve()

    def git(*args):
        return subprocess.check_output(["git", *args], cwd=target, text=True).strip()

    if Path(git("rev-parse", "--show-toplevel")).resolve() != target:
        raise ValueError("Select the project root.")
    if git("branch", "--show-current") in ("", "main", "dev", "master"):
        raise ValueError("Switch to a dedicated task branch first.")

    files = render(profile)
    # Check every destination before creating anything. Keep existing project CI intact.
    for name in files:
        dest = target / name
        if not dest.resolve().is_relative_to(target) or dest.is_symlink():
            raise ValueError(f"Unsafe destination: {dest}")
        if dest.exists() and (not dest.is_file() or dest.read_bytes() != files[name]):
            raise ValueError(f"Review existing file before integrating: {dest}")
        for folder in Path(name).parents:
            if (target / folder).exists() and not (target / folder).is_dir():
                raise ValueError(f"Expected a directory: {folder}")

    for name, contents in files.items():
        dest = target / name
        if not dest.exists():
            dest.parent.mkdir(parents=True, exist_ok=True)
            with dest.open("xb") as file:
                file.write(contents)
            print(f"Added {name}")
    print("Read .ci/README.md before merging. GitHub settings remain unchanged.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("target", type=Path)
    parser.add_argument("profile", choices=PROFILES)
    args = parser.parse_args()
    try:
        install(args.target, args.profile)
    except (OSError, ValueError, subprocess.CalledProcessError) as exc:
        parser.error(str(exc))
