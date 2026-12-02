"""Persistence for user-defined persona workflows."""

from __future__ import annotations

import json
import os
import tempfile
from dataclasses import dataclass
from pathlib import Path

from .state import user_config_dir


PERSONAS_FILE = user_config_dir() / "griffin-persona" / "personas.json"


@dataclass(frozen=True)
class Persona:
    id: str
    name: str
    component_ids: list[str]


@dataclass
class PersonaStore:
    personas: list[Persona]
    active_persona_id: str | None = None


def load() -> PersonaStore:
    if not PERSONAS_FILE.exists():
        return PersonaStore([])

    data = json.loads(PERSONAS_FILE.read_text())
    if not isinstance(data, dict) or data.get("version") != 1:
        raise ValueError(f"Unsupported persona data format in {PERSONAS_FILE}.")

    raw_personas = data.get("personas")
    if not isinstance(raw_personas, list):
        raise ValueError(f"Invalid persona list in {PERSONAS_FILE}.")

    personas = []
    seen_ids: set[str] = set()
    for item in raw_personas:
        if not isinstance(item, dict):
            raise ValueError(f"Invalid persona entry in {PERSONAS_FILE}.")
        persona_id = item.get("id")
        name = item.get("name")
        component_ids = item.get("component_ids")
        if (
            not isinstance(persona_id, str)
            or not persona_id
            or persona_id in seen_ids
            or not isinstance(name, str)
            or not name.strip()
            or not isinstance(component_ids, list)
            or any(not isinstance(component_id, str) for component_id in component_ids)
        ):
            raise ValueError(f"Invalid persona entry in {PERSONAS_FILE}.")
        seen_ids.add(persona_id)
        personas.append(Persona(persona_id, name.strip(), list(dict.fromkeys(component_ids))))

    active_id = data.get("active_persona_id")
    if active_id is not None and not isinstance(active_id, str):
        raise ValueError(f"Invalid active persona in {PERSONAS_FILE}.")
    return PersonaStore(personas, active_id)


def save(store: PersonaStore) -> None:
    PERSONAS_FILE.parent.mkdir(parents=True, exist_ok=True)
    data = {
        "version": 1,
        "active_persona_id": store.active_persona_id,
        "personas": [
            {"id": persona.id, "name": persona.name, "component_ids": persona.component_ids}
            for persona in store.personas
        ],
    }

    temporary_path = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w", encoding="utf-8", dir=PERSONAS_FILE.parent, delete=False
        ) as temporary:
            temporary_path = Path(temporary.name)
            json.dump(data, temporary, indent=2)
            temporary.write("\n")
        os.chmod(temporary_path, 0o600)
        os.replace(temporary_path, PERSONAS_FILE)
    finally:
        if temporary_path and temporary_path.exists():
            temporary_path.unlink()


def mark_active(persona_id: str) -> None:
    store = load()
    if not any(persona.id == persona_id for persona in store.personas):
        raise ValueError(f"Persona {persona_id} no longer exists.")
    store.active_persona_id = persona_id
    save(store)
