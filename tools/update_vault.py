#!/usr/bin/env python3
"""
Update a vault to a newer copy of the template, without touching what the owner wrote.

Run the NEW copy's script against the vault (the update-vault skill does this):

  python3 <new copy>/tools/update_vault.py <vault>            show what would change
  python3 <new copy>/tools/update_vault.py <vault> --apply    do it

Only the vault's machinery is considered: instructions, skills, tools, hooks. A file is
replaced only if it still matches a released version, so an owner's own edits are never
overwritten. Those are listed under YOURS, to be merged by hand.

  --record   template maintainers only: refresh tools/template-files.json (build.sh does this)
"""
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys

NEW = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RECORD = "tools/template-files.json"
VERSION = "1.1.0"
FIRST_VERSION = "1.0.1"   # vaults from before this file existed
MACHINERY = re.compile(r"^(?:\.claude/|\.githooks/|tools/|CLAUDE\.md$|START-HERE\.md$|\.gitignore$)")
SKIP = re.compile(r"(?:^|/)__pycache__/|\.pyc$|\.DS_Store$|^\.claude/settings\.local\.json$")


def is_machinery(path):
    return bool(MACHINERY.match(path)) and not SKIP.search(path) and path != RECORD


def fingerprint(data, path):
    """Hash of a file, ignoring line endings and the frontmatter keys the commit hook adds."""
    text = data.replace(b"\r\n", b"\n")
    if path.endswith(".md") and text.startswith(b"---\n"):
        head, sep, rest = text[4:].partition(b"\n---")
        if sep:
            keep = [ln for ln in head.split(b"\n")
                    if ln.strip() and not re.match(rb"(?:type|updated|links):", ln)]
            text = b"\n".join(keep) + rest
    return hashlib.sha256(text.strip()).hexdigest()[:16]


def read(root, path):
    with open(os.path.join(root, path), "rb") as f:
        return f.read()


def machinery(root):
    found = []
    for folder, dirs, files in os.walk(root):
        rel = os.path.relpath(folder, root)
        rel = "" if rel == "." else rel.replace(os.sep, "/") + "/"
        dirs[:] = [d for d in dirs if rel or d in (".claude", ".githooks", "tools")]
        found += [rel + f for f in files if is_machinery(rel + f)]
    return sorted(found)


def record():
    """Fingerprints of every released version, from git tags, so older vaults are recognised."""
    def git(*args):
        return subprocess.run(["git", "-C", NEW, *args], capture_output=True, check=True).stdout
    versions = {}
    for tag in git("tag", "--list", "v*").decode().split():
        paths = git("ls-tree", "-r", "--name-only", tag).decode().splitlines()
        versions[tag[1:]] = {p: fingerprint(git("show", f"{tag}:{p}"), p)
                             for p in paths if is_machinery(p)}
    versions[VERSION] = {p: fingerprint(read(NEW, p), p) for p in machinery(NEW)}
    with open(os.path.join(NEW, RECORD), "w", encoding="utf-8") as f:
        json.dump({"version": VERSION, "versions": versions}, f, indent=1, sort_keys=True)
        f.write("\n")


def load_record(root):
    try:
        return json.loads(read(root, RECORD))
    except (OSError, ValueError):
        return None


def inside(vault, path):
    """False if the file, or a folder above it, is a link leading somewhere else."""
    parts = path.split("/")
    expected = os.path.join(os.path.realpath(vault), *parts)
    return os.path.normcase(os.path.realpath(os.path.join(vault, *parts))) == os.path.normcase(expected)


def plan(vault):
    known = load_record(NEW)
    if not known:
        sys.exit("This copy of the template is incomplete. Download it again.")
    had = (load_record(vault) or {}).get("version", FIRST_VERSION)
    # An unknown version means the vault is newer than this copy, or damaged. Don't guess.
    if had not in known["versions"]:
        sys.exit(f"This vault is version {had}, which this copy ({VERSION}) doesn't know. "
                 "Nothing changed. Get the newest copy.")
    released = {}
    for files in known["versions"].values():
        for path, mark in files.items():
            released.setdefault(path, set()).add(mark)
    result = {"replace": [], "add": [], "yours": [], "removed": []}
    for path in machinery(NEW):
        target = os.path.join(vault, path)
        if not inside(vault, path) or (os.path.exists(target) and not os.path.isfile(target)):
            result["yours"].append(path)
        elif not os.path.exists(target):
            # Missing although their version came with it: they removed it on purpose.
            result["removed" if path in known["versions"][had] else "add"].append(path)
        else:
            mark = fingerprint(read(vault, path), path)
            if mark == fingerprint(read(NEW, path), path):
                continue
            result["replace" if mark in released.get(path, ()) else "yours"].append(path)
    return had, result


def apply(vault, result):
    """Replace and add files. If anything fails partway, put everything back."""
    before = {}
    try:
        for path in result["replace"] + result["add"] + [RECORD]:
            target = os.path.join(vault, path)
            before[target] = None
            if os.path.exists(target):
                with open(target, "rb") as f:
                    before[target] = (f.read(), os.stat(target).st_mode)
            os.makedirs(os.path.dirname(target) or vault, exist_ok=True)
            shutil.copyfile(os.path.join(NEW, path), target)
            if path.startswith(".githooks/"):
                os.chmod(target, 0o755)   # unzipping can drop this, and git then skips the hook
    except OSError as err:
        stuck = []
        for target, saved in before.items():
            try:
                if saved is None:
                    if os.path.exists(target):
                        os.remove(target)
                    continue
                with open(target, "rb") as f:
                    same = f.read() == saved[0]
                if not same:
                    with open(target, "wb") as f:
                        f.write(saved[0])
                if os.stat(target).st_mode != saved[1]:
                    os.chmod(target, saved[1])
            except OSError:
                stuck.append(target)
        note = ("Everything was put back." if not stuck else
                "These could not be put back, restore them from git:\n  " + "\n  ".join(stuck))
        sys.exit(f"The update failed: {err}\n{note}")


def check_undoable(vault, result):
    """Stop unless git holds a saved copy of every file about to be replaced."""
    def git(*args):
        return subprocess.run(["git", "-C", vault, *args], capture_output=True, text=True)
    top = git("rev-parse", "--show-toplevel")
    if top.returncode or os.path.normcase(os.path.realpath(top.stdout.strip())) != os.path.normcase(vault):
        sys.exit("This vault has no git history of its own, so an update couldn't be undone. "
                 "Nothing changed.")
    if not inside(vault, RECORD):
        sys.exit(f"{RECORD} is a link to somewhere else. Nothing changed.")
    status = git("status", "--porcelain", "-z", "--untracked-files=all")
    if status.returncode:
        sys.exit("Couldn't read this vault's git history. Nothing changed.")
    dirty = {e[3:] for e in status.stdout.split("\0") if len(e) > 3 and is_machinery(e[3:])}
    saved = set(git("ls-tree", "-r", "-z", "--name-only", "HEAD").stdout.split("\0"))
    dirty |= set(result["replace"]) - saved
    if dirty:
        sys.exit("Commit these first, so the update can be undone. Nothing changed:\n  "
                 + "\n  ".join(sorted(dirty)))


def main(argv):
    if argv == ["--record"]:
        return record()
    args = [a for a in argv if a != "--apply"]
    if len(args) != 1 or args[0].startswith("-"):
        sys.exit(__doc__)
    vault = os.path.realpath(args[0])
    if vault == os.path.realpath(NEW):
        sys.exit("Run the new copy's script, and give it the vault's folder.")
    if not all(os.path.isfile(os.path.join(vault, p)) for p in ("CLAUDE.md", "evidence-ledger.md")):
        sys.exit("That folder isn't a career vault. Nothing changed.")
    had, result = plan(vault)
    if "--apply" in argv:
        check_undoable(vault, result)
        apply(vault, result)
    done = "--apply" in argv
    print(f"{'Updated' if done else 'Would update'} {had} -> {VERSION}")
    for key, label in (("replace", "REPLACED" if done else "REPLACE"), ("add", "ADDED" if done else "ADD"),
                       ("yours", "YOURS (changed by the owner, left alone: merge by hand)"),
                       ("removed", "REMOVED EARLIER (left out)")):
        if result[key]:
            print(f"\n{label}: {len(result[key])}")
            print("\n".join(f"  {p}" for p in result[key]))
    if not any(result.values()):
        print("Everything already matches.")


if __name__ == "__main__":
    main(sys.argv[1:])
