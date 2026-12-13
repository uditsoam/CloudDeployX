"""Unit tests for CloudDeployX automation modules."""

import json
import sys
import tempfile
import unittest
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT / "automation"))

import deploy  # noqa: E402
import pages_publisher  # noqa: E402
import release_manager  # noqa: E402


class AutomationTests(unittest.TestCase):
    def test_validate_environment(self) -> None:
        self.assertEqual(release_manager.validate_environment("DEV"), "dev")
        self.assertEqual(release_manager.validate_environment(" staging "), "staging")
        self.assertEqual(release_manager.validate_environment("prod"), "prod")
        with self.assertRaises(ValueError):
            release_manager.validate_environment("qa")

    def test_validate_hosting_mode(self) -> None:
        self.assertEqual(release_manager.validate_hosting_mode("github_pages"), "github_pages")
        self.assertEqual(release_manager.validate_hosting_mode("CLOUDFRONT"), "cloudfront")
        with self.assertRaises(ValueError):
            release_manager.validate_hosting_mode("s3_website")

    def test_generate_release_id_format(self) -> None:
        rel = release_manager.generate_release_id("abc1234")
        self.assertTrue(rel.startswith("rel-"))
        self.assertTrue(rel.endswith("-abc1234"))

    def test_validate_website_source(self) -> None:
        release_manager.validate_website_source(PROJECT_ROOT / "website")

    def test_stage_release_bundle_normal_and_simulated_failure(self) -> None:
        meta = {
            "environment": "DEV",
            "version": "1.0.0",
            "release_id": "rel-test-001",
            "deployed_at": "2026-01-01T00:00:00Z",
            "git_commit": "testsha",
            "status": "STABLE",
            "previous_release_id": "none",
        }
        with tempfile.TemporaryDirectory() as tmp:
            normal_dir = Path(tmp) / "normal"
            deploy.stage_release_bundle(normal_dir, meta, simulate_failure=False)
            self.assertTrue((normal_dir / "js" / "app.js").is_file())
            staged_meta = json.loads((normal_dir / "release-info.json").read_text(encoding="utf-8"))
            self.assertEqual(staged_meta["release_id"], "rel-test-001")

            broken_dir = Path(tmp) / "broken"
            deploy.stage_release_bundle(broken_dir, meta, simulate_failure=True)
            self.assertFalse((broken_dir / "js" / "app.js").exists())

            pages_stage = Path(tmp) / "pages"
            pages_publisher.export_local_pages_stage("dev", normal_dir, pages_stage)
            self.assertTrue((pages_stage / ".nojekyll").is_file())
            self.assertTrue((pages_stage / "index.html").is_file())
            self.assertTrue((pages_stage / "dev" / "index.html").is_file())


if __name__ == "__main__":
    unittest.main()
