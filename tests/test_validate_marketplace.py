"""Run the release validator on disposable copies of the marketplace."""
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]


class MarketplaceTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        for directory in (".agents", "plugins", "scripts"):
            shutil.copytree(ROOT / directory, self.root / directory)
        shutil.copy(ROOT / "README.md", self.root)
        self.plugin = self.root / "plugins/komdosh-architect"
        self.design = self.plugin / "skills/komdosh-design"

    def validate(self, expected_error=None):
        result = subprocess.run([sys.executable, self.root / "scripts/validate_marketplace.py"],
                                capture_output=True, text=True, timeout=15)
        self.assertEqual(result.returncode, int(expected_error is not None), result.stdout + result.stderr)
        if expected_error:
            self.assertIn(expected_error, result.stdout)
            self.assertNotIn("Traceback", result.stderr)

    def test_linked_claims_helper_must_ship(self):
        script = self.plugin / "skills/komdosh-orchestrate/scripts/session_claims.py"
        script.unlink()
        self.validate("session_claims.py")

    def test_readme_link_with_fragment(self):
        with (self.root / "README.md").open("a") as out:
            out.write("\n[Documentation](missing.md#configuration)\n")
        self.validate("missing.md")

    def test_readme_has_plugin_directory_link(self):
        path = self.root / "README.md"
        path.write_text(path.read_text().replace("[development plugin](plugins/komdosh-architect)",
                                                "development plugin"))
        self.validate("does not link to plugins/komdosh-architect")

    def test_skill_reference_must_ship_inside_plugin(self):
        with (self.design / "SKILL.md").open("a") as out:
            out.write("\n[Instructions](../../../../README.md)\n")
        self.validate("README.md")

    def test_parse_discovery_metadata(self):
        ui = self.design / "agents/openai.yaml"
        for contents in ("interface: [", "interface: {}"):
            with self.subTest(contents=contents):
                ui.write_text(contents)
                self.validate("agents/openai.yaml")

    def test_duplicate_keys_in_runtime_metadata(self):
        for path, key in ((self.design / "SKILL.md", "name:"),
                          (self.design / "agents/openai.yaml", "  display_name:")):
            with self.subTest(path=path):
                original = path.read_text()
                path.write_text(original.replace(key, key + ' "ignored"\n' + key, 1))
                self.validate("duplicate")
                path.write_text(original)

    def test_native_model_has_expected_type(self):
        role = self.plugin / "skills/komdosh-orchestrate/roles/komdosh-tester.toml"
        with role.open("a") as out:
            out.write("\nmodel = 11\n")
        self.validate("model")

    def test_default_prompt_identifies_own_skill(self):
        ui = self.design / "agents/openai.yaml"
        ui.write_text(ui.read_text().replace(":komdosh-design", ":komdosh-orchestrate"))
        self.validate("default_prompt")

    def test_frontmatter_is_valid_yaml(self):
        skill = self.design / "SKILL.md"
        skill.write_text(skill.read_text().replace("description: Design", "description: [Design"))
        self.validate("SKILL.md")

    def test_semver_prerelease(self):
        path = self.plugin / ".codex-plugin/plugin.json"
        manifest = json.loads(path.read_text())
        for version, valid in (("2.5.0-01", False), ("2.5.0-rc.001", False),
                               ("2.5.0-rc.1+build.001", True), ("2.5.0-01a", True)):
            with self.subTest(version=version):
                path.write_text(json.dumps({**manifest, "version": version}))
                self.validate(None if valid else "semver")

    def test_malformed_marketplace_policy(self):
        path = self.root / ".agents/plugins/marketplace.json"
        manifest = json.loads(path.read_text())
        manifest["plugins"][0]["policy"]["installation"] = []
        path.write_text(json.dumps(manifest))
        self.validate("policy.installation")
