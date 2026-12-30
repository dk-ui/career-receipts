---
name: update-vault
description: Update this vault's instructions, skills, tools and checks to the newest version of the career-receipts template, without touching the owner's jobs, proof, CV or applications. Use when the owner says "update my vault", "is there a new version", or shares a career-vault.zip to update from.
---

# Update the vault

Only the machinery changes: `CLAUDE.md`, `START-HERE.md`, `.gitignore`, `.claude/`, `.githooks/`
and `tools/`. Never copy anything else out of the new version, and never replace the whole folder.
Talk in plain words, and warn the owner that they may be asked to approve a few steps.

## 1. Save a checkpoint

`git status --short`. If anything is uncommitted, commit it as `chore: before update`. If the
commit is blocked, fix that first. Note the commit: it's what undo goes back to.

## 2. Get the new version

Unpack it into a new temporary folder **outside the vault**, which TEMP stands for below.

- **They were sent a file:** use that `career-vault.zip` (or unzipped folder). Look in `inbox/`, then
  ask whether it's in Downloads. It contains code that will run here, so unless they've already
  said who sent it, ask, and use it only if it came from the person who gave them the vault.
- **Otherwise** get the official one:
  `curl -fL -o "TEMP/career-vault.zip" https://github.com/dk-ui/career-receipts/releases/latest/download/career-vault.zip`

If the download fails, tell them to ask whoever gave them the vault for the newest file. Don't get
it from anywhere else.

If the new copy has no `tools/update_vault.py`, it's older than this skill: stop, there's no update.

## 3. Look, then update

```bash
python3 <new copy>/tools/update_vault.py .            # shows the plan, changes nothing
python3 <new copy>/tools/update_vault.py . --apply
```

If `python3` isn't found, use `py -3` or `python` here and below.

- **If `--apply` stops with an error,** don't commit anything. Tell the owner what it said, fix the
  cause (often a file open in another program) and run it again. If it says some files couldn't be
  put back, restore exactly those from the checkpoint first.
- **YOURS** files were changed by the owner, so the script leaves them. For each, compare the
  owner's version, the new one, and the first version in this vault's git history. Add what's new
  and keep what the owner changed. If the two disagree, ask. In `.claude/settings.json`, only add.
- If nearly every file is under YOURS, the vault was built from `SETUP-PROMPT.md`, so nothing
  matches a release. Tell the owner, and ask first. Then copy the new `tools/` and `.githooks/`
  files over the ones with the same name, showing any the owner has edited. Never delete a file
  or a folder there. Merge the rest as above.
- **REMOVED EARLIER** files stay out. Mention them only if the owner asks.

## 4. Check

```bash
git config core.hooksPath .githooks
python3 -m unittest discover tools
python3 tools/privacy_scan.py --all
python3 tools/vault_integrity.py
```

The newer checks may find things the old ones missed. Show the owner anything the privacy check
finds, and ask before changing a file they wrote.

If `job-search/index.md` has no row for a file that's in that folder, add one.

**If `career-ops/` is installed,** read the version in its `package.json`. Below 2.0, this template's
job-search steps don't match it. Tell the owner, and offer to update it with its own updater, from
inside `career-ops/`: `node update-system.mjs check`, then `apply`. It keeps their CV, profile and
tracker, but copy `cv.md`, `config/`, `data/` and `modes/_profile.md` to a temporary folder first
and compare afterward. It needs Node 22.19 or newer. If they'd rather not, leave it.

## 5. Finish

Commit `chore: update vault to <version>`. Remove the zip from `inbox/` and your temporary folder.
Then tell the owner, in a few lines: what's new for them, anything you merged or need them to
decide, and that "undo the update" takes it back (`git revert` the update commit).
Ask them to start a new chat, so Claude reads the new instructions.

## Done when

- [ ] `git diff --stat <checkpoint> HEAD` lists only machinery, `MANIFEST.md`, and any index row or
      file the owner agreed to change.
- [ ] Running the script again without `--apply` shows no REPLACE or ADD.
- [ ] The tool tests pass and the privacy check is clean, or the owner has seen what it found.

## Fixes

When a check above fails, or the owner corrects the result, fix this playbook in the same turn:
change the step that let it happen, and log one line here (newest first).
