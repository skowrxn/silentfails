import contextlib
import io
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import cases  # noqa: E402

PIPE = "bash/pipeline-without-pipefail"


class CaseToolTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        shutil.copytree(ROOT / "schema", self.root / "schema")
        shutil.copytree(ROOT / "cases" / PIPE, self.root / "cases" / PIPE)
        self.case = self.root / "cases" / PIPE

    def edit(self, name, old, new):
        path = self.case / name
        text = path.read_text()
        self.assertIn(old, text)
        path.write_text(text.replace(old, new))

    def assertInvalid(self, message):
        errors = "\n".join(cases.validate(self.root))
        self.assertIn(message, errors)

    def test_valid_case(self):
        self.assertEqual(cases.validate(self.root), [])

    def test_unknown_field(self):
        self.edit("case.yaml", "tool: bash", "tool: bash\nseverity: high")
        self.assertInvalid("severity")

    def test_unknown_category(self):
        self.edit("case.yaml", "category: shell-semantics", "category: annoying")
        self.assertInvalid("annoying")

    def test_regex_detection_needs_a_pattern(self):
        self.edit("case.yaml", "  pattern:", "  # pattern:")
        self.assertInvalid("'pattern' is a required property")

    def test_id_must_match_directory(self):
        self.edit("case.yaml", f"id: {PIPE}", "id: bash/other")
        self.assertInvalid("but the directory is")

    def test_missing_dockerfile(self):
        (self.case / "Dockerfile").unlink()
        self.assertInvalid("missing Dockerfile")

    def test_unpinned_base_image(self):
        (self.case / "Dockerfile").write_text("FROM ubuntu:24.04\n")
        self.assertInvalid("sha256")

    def test_verified_needs_evidence(self):
        (self.case / "evidence/control.txt").unlink()
        self.assertInvalid("evidence/control.txt is missing")

    def test_verified_needs_evidence_of_exit_zero(self):
        self.edit("evidence/failure.txt", "exit=0", "exit=1")
        self.assertInvalid("expected exit=0, got exit=1")

    def test_evidence_must_come_from_the_stated_version(self):
        self.edit("evidence/failure.txt", "version=bash", "version=zsh")
        self.assertInvalid("different version")

    def test_false_alarm_is_rejected(self):
        self.edit("evidence/control.txt", "[silentfails] exit",
                  "cat: x: No such file or directory\n[silentfails] exit")
        self.assertInvalid("false alarm")

    def test_pattern_must_match_the_failure(self):
        self.edit("case.yaml", "No such file", "Nothing like this file")
        self.assertInvalid("does not match")

    def test_pattern_ignores_marker_lines(self):
        self.edit("case.yaml", "'^cat: .+: No such file or directory$'", "'operation=failed'")
        self.assertInvalid("does not match")

    def test_reproduce_reports_a_command_that_fails_loudly(self):
        self.edit("reproduce.sh", "bash -c 'cat", "bash -o pipefail -c 'cat")
        errors, _ = cases.reproduce(self.case)
        self.assertEqual(errors, ["failure: expected exit=0, got exit=1"])

    def test_readme_check(self):
        readme = self.root / "README.md"
        readme.write_text(f"intro\n{cases.START}\nold\n{cases.END}\noutro\n")
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(cases.main(["readme", "--check"], self.root), 1)
            self.assertEqual(cases.main(["readme"], self.root), 0)
            self.assertEqual(cases.main(["readme", "--check"], self.root), 0)
        text = readme.read_text()
        self.assertIn("1 cases, 1 verified", text)
        self.assertTrue(text.startswith("intro\n") and text.endswith("\noutro\n"))


if __name__ == "__main__":
    unittest.main()
