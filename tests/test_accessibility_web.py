"""Structural regressions only; not browser or assistive technology tests."""
import ast
import unittest
from html.parser import HTMLParser
from pathlib import Path


class Markup(HTMLParser):
    def __init__(self):
        super().__init__()
        self.elements = []

    def handle_starttag(self, tag, attrs):
        self.elements.append((tag, dict(attrs)))


class AccessibilityWebTests(unittest.TestCase):
    def test_native_labels_and_navigation(self):
        source = Path(__file__).resolve().parents[1] / "remetheon" / "web.py"
        tree = ast.parse(source.read_text(encoding="utf-8"))
        page = next(ast.literal_eval(node.value) for node in tree.body
                    if isinstance(node, ast.Assign)
                    and any(isinstance(t, ast.Name) and t.id == "PAGE" for t in node.targets))
        parsed = Markup()
        parsed.feed(page)
        by_id = {attrs["id"]: (tag, attrs) for tag, attrs in parsed.elements if "id" in attrs}
        self.assertEqual(by_id["main"][0], "main")
        self.assertEqual(by_id["problem"][0], "input")
        self.assertEqual(by_id["problem"][1]["aria-describedby"], "problem-help")
        for control in ("problem", "omega-input"):
            self.assertTrue(any(tag == "label" and attrs.get("for") == control
                                for tag, attrs in parsed.elements))
        self.assertTrue(any(tag == "a" and attrs.get("href") == "#main"
                            for tag, attrs in parsed.elements))
        self.assertEqual(by_id["equation-results"][1]["tabindex"], "-1")
        self.assertEqual(by_id["omega-results"][1]["aria-live"], "polite")
        self.assertIn(":focus-visible", page)
        self.assertIn("Read the welfare equation in words", page)
        self.assertTrue(any(tag == "math" for tag, _ in parsed.elements))


if __name__ == "__main__":
    unittest.main()
