import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from griffin_persona import persona_store, packages, state


class PersonaStoreTests(unittest.TestCase):
    def test_round_trip_and_active_persona(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "personas.json"
            with patch.object(persona_store, "PERSONAS_FILE", path):
                persona = persona_store.Persona(
                    "id-1", "Gaming + Creative", ["gm_gamemode", "cr_blender"]
                )
                store = persona_store.PersonaStore([persona])
                persona_store.save(store)
                loaded = persona_store.load()
                self.assertEqual(loaded.personas, [persona])

                persona_store.mark_active("id-1")
                self.assertEqual(persona_store.load().active_persona_id, "id-1")

    def test_reads_system_active_persona_record(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "active-persona.json"
            active = {"id": "id-1", "name": "Gaming"}
            path.write_text(json.dumps(active))
            with patch.object(state, "ACTIVE_PERSONA_FILE", path):
                self.assertEqual(state.read_active_persona(), active)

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
