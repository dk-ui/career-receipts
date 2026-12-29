---
name: leave-role
description: Run the exit sweep for leaving a job, from the day departure looks likely through the first weeks after. Covers what the employment agreement allows, references and contacts saved while access lasts, closing evidence gaps with what is the owner's to keep, pay and benefits loose ends, and the new employer's paperwork. Use when an offer is close, notice is planned or given, a layoff or separation agreement arrives, or the owner says "I'm leaving", "exit checklist" or "before I lose access".
---

# Leave a role

Finish the chapter while the doors are still open. After the last day the work email stops,
colleagues get slower to answer, and the only evidence left is what's already in the vault.

**This skill never** sends a message, copies an employer's files, or gives legal advice. It
drafts, lists and files. The owner sends and signs. Anything marked ⚖️ goes to an employment
lawyer first.

## 0. Start the tracker

If the job has no chapter yet, run `add-chapter` first.

Create `chapters/<slug>/exit-YYYY-MM-DD.md` (`type: doc`) with one checklist per section
below, and add it to the chapter's `index.md`. Later sessions resume from this file. Record
four dates: offer signed, notice given, last day, and **access ends**, which can be the moment
notice is given. Plan backward from access ends.

## 1. What the agreement allows (before anything is copied)

Ask for the employment agreement and read it. Record:

- **Return of property.** If files must come back, nothing new leaves the employer's systems:
  no exports, screenshots or decks. Employer material already in the vault is a ⚖️ question.
- **Noncompete and non-solicits.** What they cover, when they end, and whether the new
  employer looks clearly fine, restricted, or unclear (⚖️). Rules vary by state and country.
- **Disclosure duties** to the old or new employer.
- **A separation or severance agreement,** if there is one: list every release,
  non-disparagement, cooperation and repayment clause ⚖️ before they sign. Note any deadline.

## 2. People

- **Personal email and phone for every reference, before access ends.** This is the step most
  often skipped and the costliest to skip.
- One ask per person, each tied to a different claim: a LinkedIn recommendation, a written
  quote with permission to use it, or agreeing to be a reference. Draft them; the owner sends.
- Log who was asked, what for, when, and the answer.

## 3. Evidence

For each open gap in the chapter and each 🔴 or 🔵 ledger row, pick one:

- **From memory:** dates, team size, what they did, numbers they can stand behind. Record as 🔵.
- **From public sources:** press releases, the company's site, public talks. Link the source.
- **From people:** a colleague confirming a figure in writing, from a personal email.
- **Retire it:** take the claim off the CV and say so in the ledger.

Then write the story of the role into the chapter README while the details are fresh.

## 4. Money and admin

Record decisions and dates only, never account numbers.

- Final paycheck, unused time off, last expenses
- When health cover ends, and what bridges it
- Retirement account: leave it, move it, or roll it over
- Bonus or equity: what's lost by leaving, and when it would have paid
- Equipment to return; personal logins and two-factor codes moved off work devices
- Address for final tax forms

## 5. The new employer's paperwork

- List the owner's own projects before they sign an invention assignment. ⚖️ if it reaches
  beyond the job.
- Check outside-work rules against any side work.
- Disclose old covenants where step 1 says they must.

## 6. Close the chapter

- Chapter README: end date, final title, past tense, and one neutral line on why it ended.
- Update the ledger, then run `sync-cv` (or `sync-career-ops`) so the CV changes tense too.
- Commit `docs: <slug> exit sweep`. Keep the tracker as the record.

## Done when

- [ ] Every reference has a personal contact saved.
- [ ] Every gap in the chapter is closed, retired, or has a named person to ask.
- [ ] Every ⚖️ item has an answer or an appointment.
- [ ] `python3 tools/claims_check.py` lists no number on the CV.

## Fixes

When a check above fails, or the owner corrects the result, fix this playbook in the same turn:
change the step that let it happen, and log one line here (newest first).
