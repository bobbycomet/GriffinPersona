import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from griffin_persona import packages, presets, state


class PresetTests(unittest.TestCase):
    def test_reads_system_active_persona_record(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "active-persona.json"
            active = {"id": "id-1", "name": "Gaming"}
            path.write_text(json.dumps(active))
            with patch.object(state, "ACTIVE_PERSONA_FILE", path):
                self.assertEqual(state.read_active_persona(), active)

    def test_presets_are_the_fixed_choices(self):
        self.assertEqual(
            presets.PRESET_ORDER,
            ("Gaming", "Streaming", "Production", "General", "Developer"),
        )

    def test_mixed_presets_merge_components_without_duplicates(self):
        components = presets.resolve_components(
            ["Streaming", "Gaming"], ["nvidia"]
        )
        component_ids = [component.id for component in components]
        self.assertIn("gm_gamemode", component_ids)
        self.assertIn("cr_obs", component_ids)
        self.assertIn("nv_driver", component_ids)
        self.assertEqual(len(component_ids), len(set(component_ids)))
        self.assertEqual(
            presets.identity(["Streaming", "Gaming"], components)["name"],
            "Mixed (Gaming + Streaming)",
        )

    def test_gpu_packages_follow_detected_vendor(self):
        component_ids = {
            component.id
            for component in presets.resolve_components(["General"], ["amd"])
        }
        self.assertIn("amd_mesa", component_ids)
        self.assertNotIn("nv_driver", component_ids)
        self.assertNotIn("intel_mesa", component_ids)

    def test_all_presets_have_a_mixed_identity(self):
        selected = list(presets.PRESET_ORDER)
        components = presets.resolve_components(selected, ["unknown"])
        identity = presets.identity(selected, components)
        self.assertEqual(identity["id"], "mixed-gaming-streaming-production-general-developer")
        self.assertEqual(identity["name"], "Mixed (all presets)")

    def test_empty_or_unknown_preset_selection_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "at least one"):
            presets.identity([], [])
        with self.assertRaisesRegex(ValueError, "Unknown persona preset"):
            presets.resolve_components(["Custom"], [])

    def test_component_catalog_has_unique_ids_and_no_unhandled_rows(self):
        components = packages.all_components()
        self.assertEqual(len(components), len({component.id for component in components}))
        self.assertTrue(all(component.packages or component.user_action for component in components))

    def test_invalid_component_cannot_be_silently_ignored(self):
        from griffin_persona.actions import build_plan

        with self.assertRaisesRegex(ValueError, "no supported package or action handler"):
            build_plan([packages.Component("broken", "Broken", "No action")])
        with self.assertRaisesRegex(ValueError, "no supported package or action handler"):
            build_plan([
                packages.Component("broken", "Broken", "Unknown action", user_action="unknown")
            ])


if __name__ == "__main__":
    unittest.main()
