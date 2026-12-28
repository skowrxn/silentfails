import re
import unittest
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
FORMS = ROOT / ".github" / "ISSUE_TEMPLATE"
INPUT_TYPES = {"input", "textarea", "dropdown", "checkboxes"}


class IssueFormTest(unittest.TestCase):
    """Catch mistakes that make GitHub drop an issue form without an error."""

    def forms(self):
        paths = sorted(p for p in FORMS.glob("*.yml") if p.name != "config.yml")
        self.assertTrue(paths)
        return paths

    def test_forms_are_valid(self):
        for path in self.forms():
            with self.subTest(form=path.name):
                form = yaml.safe_load(path.read_text())
                for key in ("name", "description", "body"):
                    self.assertTrue(form.get(key), key)
                ids = []
                for item in form["body"]:
                    kind = item["type"]
                    self.assertIn(kind, INPUT_TYPES | {"markdown"})
                    if kind == "markdown":
                        self.assertTrue(item["attributes"]["value"].strip())
                        continue
                    self.assertTrue(item["attributes"]["label"].strip())
                    self.assertRegex(item["id"], r"^[a-z0-9_-]+$")
                    ids.append(item["id"])
                    if kind == "dropdown":
                        options = item["attributes"]["options"]
                        self.assertEqual(len(options), len(set(options)))
                self.assertTrue(ids)
                self.assertEqual(len(ids), len(set(ids)))

    def test_categories_match_schema(self):
        schema = (ROOT / "schema" / "case.schema.json").read_text()
        categories = set(re.search(r'"category": \{"enum": \[([^\]]*)\]', schema).group(1)
                         .replace('"', "").replace(" ", "").split(","))
        form = yaml.safe_load((FORMS / "new-case.yml").read_text())
        dropdown = next(i for i in form["body"] if i.get("id") == "category")
        named = {o.split(" ")[0] for o in dropdown["attributes"]["options"]} - {"not"}
        self.assertEqual(named, categories)

    def test_config_links_exist(self):
        config = yaml.safe_load((FORMS / "config.yml").read_text())
        for link in config.get("contact_links", []):
            prefix = "https://github.com/skowrxn/silentfails/blob/main/"
            if link["url"].startswith(prefix):
                self.assertTrue((ROOT / link["url"][len(prefix):]).is_file(), link["url"])


if __name__ == "__main__":
    unittest.main()
