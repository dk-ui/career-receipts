"""A resume that hiring software would misread is reported. Run: python3 -m unittest discover tools"""
import os
import sys
import tempfile
import unittest
import zipfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ats_check as ats

NS = 'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"'
CV = """---
type: doc
---

# Robin Castellane

**Email:** robin@example.com

## Experience

### Fernhollow Logistics — Senior Operations Lead
*Mar 2022 – present*

- Cut dock-to-stock time 39% across three warehouses with scan-as-you-go putaway and training
  for every shift lead, then reduced mispicks after rolling out the slotting standard

### Quillmont Home Health — Operations Manager
*Jun 2019 – Feb 2022*

- Brought missed home visits down with a daily conflict report and dedicated rescheduling desk
"""


def para(text):
    return f"<w:p><w:r><w:t>{text}</w:t></w:r></w:p>"


def lines():
    return [ats.plain(ln) for ln in CV.split("---\n", 2)[2].splitlines() if ln.strip()]


class AtsCheck(unittest.TestCase):
    def docx(self, body, header=None):
        f = tempfile.NamedTemporaryFile(suffix=".docx", delete=False)
        f.close()
        self.addCleanup(os.remove, f.name)
        with zipfile.ZipFile(f.name, "w") as z:
            z.writestr("word/document.xml", f"<w:document {NS}><w:body>{body}</w:body></w:document>")
            if header:
                z.writestr("word/header1.xml", f"<w:hdr {NS}>{para(header)}</w:hdr>")
        return f.name

    def problems(self, body, header=None):
        return " | ".join(ats.check(self.docx(body, header), CV))

    def test_plain_file_passes(self):
        self.assertEqual(self.problems("".join(map(para, lines()))), "")
        self.assertEqual(self.problems("".join(map(para, lines())), header="Page 1 of 2"), "")

    def test_layout_that_breaks_reading(self):
        body = "".join(map(para, lines()))
        self.assertIn("table", self.problems(f"<w:tbl><w:tr><w:tc>{body}</w:tc></w:tr></w:tbl>"))
        self.assertIn("columns", self.problems(body + '<w:sectPr><w:cols w:num="2"/></w:sectPr>'))
        self.assertIn("graphic", self.problems(body + "<w:p><w:r><w:drawing/></w:r></w:p>"))

    def test_contact_details_in_the_header(self):
        body = "".join(para(ln) for ln in lines() if "@" not in ln)
        found = self.problems(body, header="robin@example.com")
        self.assertIn("header or footer", found)
        self.assertIn('can\'t find "robin@example.com"', found)

    def test_jobs_read_out_of_order(self):
        ls = lines()
        i = next(n for n, ln in enumerate(ls) if ln.startswith("Quillmont"))
        j = next(n for n, ln in enumerate(ls) if ln.startswith("Fernhollow"))
        self.assertIn("out of order", self.problems("".join(map(para, ls[:j] + ls[i:] + ls[j:i]))))

    def test_missing_job_and_picture_of_a_page(self):
        body = "".join(para(ln.replace("Quillmont", "Qu1llm0nt")) for ln in lines())
        self.assertIn("Quillmont Home Health", self.problems(body))
        self.assertIn("almost no text", self.problems(para("Robin")))

    def test_career_ops_heading_style(self):
        md = CV.replace("# Robin", "# CV -- Robin").replace(" — ", " -- ")
        self.assertEqual(ats.compare("\n".join(lines()), md), [])

    def test_other_files_are_never_called_fine(self):
        with self.assertRaises(ats.NotChecked):
            ats.check("resume.pages")
        bad = tempfile.NamedTemporaryFile(suffix=".docx", delete=False)
        bad.write(b"not a zip")
        bad.close()
        self.addCleanup(os.remove, bad.name)
        self.assertEqual(ats.main([bad.name]), 2)


if __name__ == "__main__":
    unittest.main()
