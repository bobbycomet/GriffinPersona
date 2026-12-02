import os
import subprocess
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
APP_RUN = ROOT / "tools" / "appimage" / "AppRun"


class AppImageLauncherTests(unittest.TestCase):
    def test_extracted_appdir_is_removed_and_exit_code_is_preserved(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            temp_root = Path(temp_dir)
            app_dir = temp_root / "appimage_extracted_test"
            app_path = app_dir / "usr/lib/griffin-persona/app/griffin-persona"
            app_path.parent.mkdir(parents=True)
            marker = temp_root / "launcher-env.txt"
            app_path.write_text(
                "#!/bin/sh\n"
                "printf '%s\\n%s\\n' \"$GRIFFIN_PERSONA_HELPER\" \"$1\" > \"$MARKER\"\n"
                "exit 23\n"
            )
            app_path.chmod(0o755)
            launcher = app_dir / "AppRun"
            launcher.write_bytes(APP_RUN.read_bytes())
            launcher.chmod(0o755)

            result = subprocess.run(
                [str(launcher), "test-argument"],
                check=False,
                env={**os.environ, "MARKER": str(marker)},
            )

            self.assertEqual(result.returncode, 23)
            self.assertFalse(app_dir.exists())
            self.assertEqual(
                marker.read_text().splitlines(),
                [
                    str(app_dir / "usr/lib/griffin-persona/helper/griffin-persona-helper"),
                    "test-argument",
                ],
            )

    def test_regular_appdir_is_not_removed(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            app_dir = Path(temp_dir) / "AppDir"
            app_path = app_dir / "usr/lib/griffin-persona/app/griffin-persona"
            app_path.parent.mkdir(parents=True)
            app_path.write_text("#!/bin/sh\nexit 0\n")
            app_path.chmod(0o755)
            launcher = app_dir / "AppRun"
            launcher.write_bytes(APP_RUN.read_bytes())
            launcher.chmod(0o755)

            result = subprocess.run([str(launcher)], check=False)

            self.assertEqual(result.returncode, 0)
            self.assertTrue(app_dir.exists())


if __name__ == "__main__":
    unittest.main()
