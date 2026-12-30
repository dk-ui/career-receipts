# Getting past hiring software, honestly

An ATS (applicant tracking system) is the software companies use to collect applications. The aim
is that it reads the resume correctly and a person finds it. Never add a skill, title, keyword or
number that isn't true to get there, and never hide text in the file.

*Checked 2026-12-30. ✔ = on the company's own help page. Others are common advice, less certain.*

## What matters

1. **Answer the yes/no questions carefully.** Some systems let an employer reject automatically on
   form answers, such as work authorization, location, a license or years of experience.
   ✔ [Ashby](https://docs.ashbyhq.com/auto-reject-applications)
2. **The file has to be readable.** Images instead of text, graphics, tables, columns, and headers or
   footers can stop it being read, and so can a file over 2.5MB.
   ✔ [Greenhouse](https://support.greenhouse.io/hc/en-us/articles/200989175-Unsuccessful-resume-parse)
3. **Use the posting's own words where they're true.** People search by those words, and some systems
   rank by them. If the posting says "customer retention" and theirs says "kept clients", use the
   posting's phrase. Write out a term once with its short form: "applicant tracking system (ATS)".

## Before they apply

- Find the posting's hard requirements: work authorization, location or days on site, license or
  degree, years, language, pay. Compare each with `profile/README.md` and the vault.
- **One they don't meet:** tell them before any tailoring. They may be rejected automatically, so
  the better move may be to skip it or contact a person there first. Never suggest a false answer.
- **One that's unclear:** ask them.

## Filling in the form

- **Answer every written question, and answer what it asks.** Some systems check long answers
  automatically, and a blank or unrelated one can be marked as not meeting the criteria.
  ✔ [Ashby](https://docs.ashbyhq.com/ai-assisted-application-review)
- **Use their true current location, and their own phone number and email.** Some employers run fraud
  checks that compare the location with the phone number and internet address. A mismatch can be
  flagged, though a flag isn't proof of fraud. If theirs won't match for an honest reason, such as a
  recent move, suggest they say so in the application.
  ✔ [Greenhouse](https://support.greenhouse.io/hc/en-us/articles/42738009117467-Fraud-Detection)

## The file

- PDF exported from text, or `.docx`. If the form asks for one, use that.
- One column. No tables, text boxes, icons, photos, or skill bars. Contact details in the page
  itself, not the header.
- Plain section names: Summary, Experience, Education, Skills. Each job shows title, employer and
  dates, newest first.
- Test the finished file against the CV it came from, and fix every CHECK line:
  `python3 tools/ats_check.py <file> <the cv.md it was made from>`
- After uploading, look at what the form filled in by itself. If it's wrong, correct it there.

## Don't believe

- "75% of resumes are rejected by ATS": no study behind it.
- "ATS scores" from resume websites. They aren't the employer's score.
- Hidden white text or pasted keyword lists. A person reads it in the end.
