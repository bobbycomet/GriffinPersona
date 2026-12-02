import importlib.machinery
import importlib.util
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch


HELPER_PATH = Path(__file__).resolve().parents[1] / "helper" / "griffin-persona-helper"
LOADER = importlib.machinery.SourceFileLoader("griffin_persona_helper", str(HELPER_PATH))
SPEC = importlib.util.spec_from_loader(LOADER.name, LOADER)
helper = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(helper)


class HelperRollbackTests(unittest.TestCase):
    def test_active_persona_update_preserves_kernel_autotune_state(self):
        with tempfile.TemporaryDirectory() as directory:
            state_path = Path(directory) / "state.json"
            original = {"device_type": "laptop", "kernel_version": "6.12.0"}
            state_path.write_text(json.dumps(original))
            active = {"id": "p1", "name": "Gaming", "component_ids": ["gm_gamemode"]}

            updated = helper.write_kernel_autotune_persona(state_path, active)

            self.assertTrue(updated)
            saved = json.loads(state_path.read_text())
            self.assertEqual(saved["device_type"], "laptop")
            self.assertEqual(saved["kernel_version"], "6.12.0")
            self.assertEqual(saved["active_persona"], active)

    def test_legacy_history_is_rejected_as_unsafe(self):
        with tempfile.TemporaryDirectory() as directory:
            history_path = Path(directory) / "history.json"
            history_path.write_text(json.dumps([{"action": "apt_install", "packages": ["git"]}]))
            with patch.object(helper, "HISTORY_FILE", history_path):
                with self.assertRaisesRegex(helper.HelperError, "refusing an unsafe rollback"):
                    helper.op_rollback({"history_index": 0}, [])

    def test_rollback_removes_only_packages_recorded_as_new(self):
        with tempfile.TemporaryDirectory() as directory:
            history_path = Path(directory) / "history.json"
            history_path.write_text(json.dumps([{
                "action": "apt_install",
                "packages": ["git", "curl"],
                "new_packages": ["curl"],
            }]))
            with patch.object(helper, "HISTORY_FILE", history_path), patch.object(
                helper, "sh"
            ) as run_command:
                helper.op_rollback({"history_index": 0}, [])

            run_command.assert_called_once_with(
                ["apt-get", "remove", "-y", "curl"], [], timeout=600
            )
            self.assertTrue(json.loads(history_path.read_text())[0]["rolled_back"])

    def test_repo_rollback_accepts_packages_from_its_allowlisted_repo(self):
        with tempfile.TemporaryDirectory() as directory:
            history_path = Path(directory) / "history.json"
            source_path = Path(directory) / "vendor.list"
            source_path.write_text("deb https://example.invalid stable main\n")
            history_path.write_text(json.dumps([{
                "action": "add_repo_and_install",
                "repo_id": "vendor",
                "repo_list_preexisting": False,
                "new_packages": ["third-party-pkg"],
            }]))
            repo_catalog = {
                "vendor": {
                    "packages": ["third-party-pkg"],
                    "list_path": str(source_path),
                }
            }
            with (
                patch.object(helper, "HISTORY_FILE", history_path),
                patch.object(helper, "REPO_CATALOG", repo_catalog),
                patch.object(helper, "sh") as run_command,
            ):
                helper.op_rollback({"history_index": 0}, [])

            run_command.assert_called_once_with(
                ["apt-get", "remove", "-y", "third-party-pkg"], [], timeout=600
            )
            self.assertFalse(source_path.exists())


if __name__ == "__main__":
    unittest.main()
