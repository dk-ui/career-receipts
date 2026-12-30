#!/usr/bin/env python3
"""
Can hiring software read this resume? Pulls the text out of the finished file the way an
applicant tracking system (ATS) would, and compares it with the CV it was made from.

  python3 tools/ats_check.py <resume.pdf or .docx> [cv.md]

Prints CHECK lines to fix. Exit 0: reads cleanly, 1: something to fix, 2: couldn't be checked.
It tests whether the file can be READ. It can't predict a score or an interview.
"""
import os
import re
import shutil
import subprocess
import sys
import unicodedata
import xml.etree.ElementTree as ET
import zipfile

MAX_BYTES = 2_500_000        # Greenhouse doesn't parse resumes over 2.5MB
MAX_PART = 20_000_000
W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
MAC_PDF = """ObjC.import('PDFKit');
function run(a) { const d = $.PDFDocument.alloc.initWithURL($.NSURL.fileURLWithPath(a[0]));
  return d.isNil() ? '' : (ObjC.unwrap(d.string) || ''); }"""


class NotChecked(Exception):
    pass


def docx(path):
    """(text, problems) from a Word file."""
    problems = []
    try:
        with zipfile.ZipFile(path) as z:
            def part(name):
                if z.getinfo(name).file_size > MAX_PART:
                    raise NotChecked("the file is too large to read")
                raw = z.read(name)
                if b"<!DOCTYPE" in raw or b"<!ENTITY" in raw:
                    raise NotChecked("the file isn't a normal Word document")
                return ET.fromstring(raw)
            body = part("word/document.xml")
            edges = [n for n in z.namelist() if re.match(r"word/(?:header|footer)\d*\.xml$", n)]
            edge_text = " ".join(words_in(part(n)) for n in edges)
    except (zipfile.BadZipFile, KeyError, ET.ParseError, OSError) as err:
        raise NotChecked(f"the Word file couldn't be opened ({err})") from err
    if next(body.iter(W + "tbl"), None) is not None:
        problems.append("it uses a table. Use plain lines instead")
    if next(body.iter(W + "txbxContent"), None) is not None:
        problems.append("it uses a text box. Move that text into the page")
    if next(body.iter(W + "drawing"), None) is not None or next(body.iter(W + "pict"), None) is not None:
        problems.append("it has an image or graphic. Take it out")
    if any((c.get(W + "num") or "1") != "1" for c in body.iter(W + "cols")):
        problems.append("it has columns. Use one column")
    if re.search(r"[A-Za-z]{2}", re.sub(r"(?i)\bpage\b|\bof\b", "", edge_text)):
        problems.append("there is text in the header or footer. Move it into the page")
    return "\n".join(words_in(p) for p in body.iter(W + "p")), problems


def words_in(node):
    out = []
    for el in node.iter():
        if el.tag == W + "t":
            out.append(el.text or "")
        elif el.tag in (W + "tab", W + "br", W + "cr", W + "p"):
            out.append(" ")
    return "".join(out)


def pdf(path):
    """Text from a PDF, with whichever reader this computer has."""
    commands = []
    if shutil.which("pdftotext"):
        commands.append(["pdftotext", "-enc", "UTF-8", path, "-"])
    if sys.platform == "darwin":
        commands.append(["osascript", "-l", "JavaScript", "-e", MAC_PDF, path])
    for command in commands:
        try:
            out = subprocess.run(command, capture_output=True, timeout=60)
        except (OSError, subprocess.TimeoutExpired):
            continue
        if out.returncode == 0:
            return out.stdout.decode("utf-8", "replace")
    try:
        import pypdf
    except ImportError:
        raise NotChecked("this computer has nothing to read PDFs with. Check a Word copy instead") from None
    try:
        return "\n".join(page.extract_text() or "" for page in pypdf.PdfReader(path).pages)
    except Exception as err:   # pypdf raises many kinds for a damaged file
        raise NotChecked(f"the PDF couldn't be read ({err})") from err


def flat(text):
    text = unicodedata.normalize("NFKC", text).lower().replace("\u00ad", "")
    return " ".join(re.sub(r"[^\w@.+%$]+", " ", text).replace("_", " ").split())


def plain(line):
    line = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", line)
    return re.sub(r"[*`#>|]|<!--.*?-->", " ", line).strip()


def cv_parts(md):
    """What must survive: the name, each job's heading parts, dates, email."""
    if md.startswith("---\n"):
        md = md.partition("\n---")[2].partition("\n")[2]
    names, jobs, dates, after_job = [], [], [], False
    for line in md.splitlines():
        text = plain(line)
        if line.startswith("### "):
            jobs.append([p for p in re.split(r"\s+(?:[—–|]|--?)\s+|,\s+", text) if flat(p)])
            after_job = True
        elif line.startswith("#"):
            if line.startswith("# "):
                names.append(re.sub(r"^(?:cv|resume|résumé)\s*(?:[—–:|]|--?)\s*", "", text, flags=re.I))
            after_job = False
        elif text and after_job:
            dates += re.findall(r"\b(?:19|20)\d{2}\b", text)
            after_job = False
    emails = re.findall(r"[\w.+-]+@[\w-]+\.[\w.-]*\w", md)
    return md, names, jobs, dates, emails


def compare(text, md):
    problems = []
    got = flat(text)
    md, names, jobs, dates, emails = cv_parts(md)
    for what in names + emails:
        if flat(what) not in got:
            problems.append(f"software can't find \"{what}\"")
    for year in sorted(set(dates)):
        if year not in got:
            problems.append(f"software can't find the year {year}")
    at = 0
    for parts in jobs:
        missing = [p for p in parts if flat(p) not in got]
        if missing:
            problems += [f"software can't find \"{p}\"" for p in missing]
            continue
        spot = min(got.find(flat(p), at) for p in parts)
        if spot < 0:
            problems.append(f"\"{', '.join(parts)}\" is read out of order. Use one column, no tables")
        else:
            at = spot
    want = {w for w in (w.strip(".+") for w in flat(plain(md)).split()) if len(w) > 3}
    lost = want - {w.strip(".+") for w in got.split()}
    if want and len(lost) / len(want) > 0.1:
        problems.append(f"{len(lost)} of {len(want)} words in the CV don't come through, such as "
                        + ", ".join(sorted(lost)[:8]))
    return problems


def check(path, md=None):
    kind = os.path.splitext(path)[1].lower()
    problems = []
    if kind == ".docx":
        text, problems = docx(path)
    elif kind == ".pdf":
        text = pdf(path)
    else:
        raise NotChecked("send a .pdf or .docx, which every system accepts, and check that")
    if os.path.getsize(path) > MAX_BYTES:
        problems.append("it's over 2.5MB, which some systems won't read. Take out images")
    if len(flat(text).split()) < 40:
        return problems + ["almost no text can be read. It may be a picture of a page: export it as text"]
    return problems + (compare(text, md) if md is not None else [])


def main(argv):
    if not 1 <= len(argv) <= 2:
        print(__doc__)
        return 2
    try:
        md = None
        if len(argv) == 2:
            with open(argv[1], encoding="utf-8") as f:
                md = f.read()
        problems = check(argv[0], md)
    except (NotChecked, OSError, UnicodeDecodeError) as err:
        print(f"NOT CHECKED: {err}")
        return 2
    for p in problems:
        print(f"CHECK: {p}")
    if not problems:
        print("Hiring software can read this file"
              + (" and everything on the CV comes through in order." if md is not None else "."))
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
