"""Website static integrity and security hygiene tests."""

import re
import sys
import unittest
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
WEBSITE_DIR = PROJECT_ROOT / "website"


class WebsiteValidationTests(unittest.TestCase):
    def test_required_pages_and_assets_exist(self) -> None:
        expected = [
            "index.html",
            "about.html",
            "services.html",
            "contact.html",
            "error.html",
            "css/style.css",
            "js/app.js",
            "assets/logo.svg",
            "assets/cyber-topology.svg",
        ]
        for rel in expected:
            path = WEBSITE_DIR / rel
            self.assertTrue(path.is_file(), f"Missing website file: {rel}")
            self.assertGreater(path.stat().st_size, 0, f"Empty website file: {rel}")

    def test_html_pages_include_banner_and_scripts(self) -> None:
        for html_name in ("index.html", "about.html", "services.html", "contact.html", "error.html"):
            content = (WEBSITE_DIR / html_name).read_text(encoding="utf-8")
            self.assertIn("CloudDeployX", content, f"{html_name} missing brand text")
            self.assertIn("data-meta=\"env\"", content, f"{html_name} missing env metadata tag")
            self.assertIn("./css/style.css", content, f"{html_name} missing stylesheet link")
            self.assertIn("./js/app.js", content, f"{html_name} missing app.js script")

        index_html = (WEBSITE_DIR / "index.html").read_text(encoding="utf-8")
        self.assertIn("data-meta=\"hosting-mode\"", index_html)

    def test_no_hardcoded_aws_keys_in_website(self) -> None:
        pattern = re.compile(r"AKIA[0-9A-Z]{16}")
        for path in WEBSITE_DIR.rglob("*"):
            if path.is_file() and path.suffix in {".html", ".css", ".js", ".svg", ".json"}:
                text = path.read_text(encoding="utf-8", errors="ignore")
                self.assertIsNone(pattern.search(text), f"Potential AWS key found in {path}")


if __name__ == "__main__":
    unittest.main()
