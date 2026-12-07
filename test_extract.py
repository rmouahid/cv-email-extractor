"""Offline tests: Claude is replaced by a stub, so they are free and fast."""
import contextlib
import csv
import io
import os
import subprocess
import sys
import tempfile
import unittest
from email.message import EmailMessage
from pathlib import Path
from unittest.mock import patch

import extract

EMPTY = {field: [] for field in extract.FIELDS}


def make_email(body=None, subtype="plain", pdf=False):
    message = EmailMessage()
    message["From"] = "Ana Diaz <ana@example.com>"
    message["Subject"] = "Application"
    if body is not None:
        message.set_content(body, subtype=subtype)
    if pdf:
        message.add_attachment(
            b"%PDF-1.4", maintype="application", subtype="pdf", filename="cv.pdf"
        )
    return message


class ExtractTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        (self.root / "samples").mkdir()

    def add(self, name, message):
        path = self.root / "samples" / name
        path.write_bytes(message.as_bytes())
        return path

    def run_main(self, ask):
        """Run main() on the test emails; return its exit code and CSV rows."""
        code = 0
        with patch.object(extract, "ROOT", self.root), \
                patch.object(extract, "ask_claude", ask), \
                contextlib.redirect_stdout(io.StringIO()), \
                contextlib.redirect_stderr(io.StringIO()):
            try:
                extract.main()
            except SystemExit as error:
                code = error.code
        with open(self.root / "output.csv", newline="", encoding="utf-8") as file:
            return code, list(csv.reader(file))[1:]

    def test_html_only_email_is_read_as_text(self):
        html = "<style>p {color: red}</style><p>Ana <b>Di</b>az</p><p>Tel: 07700&nbsp;900111</p>"
        self.add("a.eml", make_email(html, "html"))
        seen = []
        self.run_main(lambda text: seen.append(text) or EMPTY)
        words = " ".join(seen[0].split())
        self.assertTrue(words.endswith("Application Ana Diaz Tel: 07700 900111"), words)

    def test_missing_value_mentions_unread_attachment(self):
        self.add("a.eml", make_email("CV attached.", pdf=True))
        _, rows = self.run_main(lambda text: EMPTY)
        self.assertEqual(rows, [["Not stated (attachment not read)"] * 4])

    def test_email_with_only_a_pdf_does_not_crash(self):
        self.add("a.eml", make_email(pdf=True))
        code, rows = self.run_main(lambda text: EMPTY)
        self.assertEqual(code, 0)
        self.assertEqual(rows, [["Not stated (attachment not read)"] * 4])

    def test_one_failure_keeps_the_other_rows(self):
        self.add("a.eml", make_email("bad"))
        self.add("b.eml", make_email("Ana Diaz"))

        def ask(text):
            if "bad" in text:
                raise RuntimeError("Claude call failed")
            return {**EMPTY, "name": ["Ana Diaz"]}

        code, rows = self.run_main(ask)
        self.assertEqual(code, 1)
        self.assertEqual(rows, [
            ["ERROR: a.eml", "ERROR", "ERROR", "ERROR"],
            ["Ana Diaz", "Not stated", "Not stated", "Not stated"],
        ])

    def test_rows_are_saved_before_an_interruption(self):
        self.add("a.eml", make_email("Ana Diaz"))
        self.add("b.eml", make_email("stop"))

        def ask(text):
            if "stop" in text:
                raise KeyboardInterrupt
            return {**EMPTY, "name": ["Ana Diaz"]}

        with self.assertRaises(KeyboardInterrupt):
            self.run_main(ask)
        self.assertIn("Ana Diaz", (self.root / "output.csv").read_text(encoding="utf-8"))

    def test_slow_claude_call_times_out(self):
        fake = self.root / "claude"
        fake.write_text("#!/bin/sh\nexec sleep 3\n")
        fake.chmod(0o755)
        path = f"{self.root}{os.pathsep}{os.environ['PATH']}"
        with patch.dict(os.environ, PATH=path), \
                patch.object(extract, "TIMEOUT", 0.2, create=True):
            with self.assertRaises(subprocess.TimeoutExpired):
                extract.ask_claude("hello")

    def test_email_cannot_mention_a_local_file(self):
        """The CLI replaces @path with the file's contents, even without tools."""
        fake = self.root / "claude"
        fake.write_text(
            f"#!{sys.executable}\nimport json, sys\n"
            "print(json.dumps({'structured_output': sys.stdin.read()}))\n"
        )
        fake.chmod(0o755)
        path = f"{self.root}{os.pathsep}{os.environ['PATH']}"
        with patch.dict(os.environ, PATH=path):
            sent = extract.ask_claude("ana@example.com, CV: @/etc/passwd")
        self.assertEqual(sent, "ana(at)example.com, CV: (at)/etc/passwd")

    def test_formula_is_neutralised_in_the_csv(self):
        self.add("a.eml", make_email('=HYPERLINK("http://x.example") +cmd'))
        _, rows = self.run_main(lambda text: {
            **EMPTY, "name": ['=HYPERLINK("http://x.example")'], "role": ["+cmd"]
        })
        self.assertEqual(rows[0][0], '\'=HYPERLINK("http://x.example")')
        self.assertEqual(rows[0][2], "'+cmd")

    def test_phone_numbers_keep_their_plus_sign(self):
        self.add("a.eml", make_email("+44 7700 900123 or +33 6 39 98 12 34"))
        _, rows = self.run_main(lambda text: {
            **EMPTY, "phone": ["+44 7700 900123", "+33 6 39 98 12 34"]
        })
        self.assertEqual(rows[0][1], "+44 7700 900123 / +33 6 39 98 12 34")


if __name__ == "__main__":
    unittest.main()
