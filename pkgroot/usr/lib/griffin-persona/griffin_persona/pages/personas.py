"""User-defined, composable persona workflows."""

from __future__ import annotations

import uuid

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (
    QComboBox, QHBoxLayout, QLabel, QLineEdit, QListWidget, QListWidgetItem,
    QMessageBox, QPushButton, QVBoxLayout, QWidget,
)

from .. import actions, packages, persona_store, state
from ..widgets import confirm_and_apply, section_subtitle, section_title


class PersonasPage(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.addWidget(section_title("Personas"))
        layout.addWidget(section_subtitle(
            "Build and save as many named workflows as you like. Mix components from "
            "any section, then preview and apply one persona at a time."
        ))

        self.store_error = ""
        try:
            self.store = persona_store.load()
        except (OSError, ValueError) as error:
            self.store = persona_store.PersonaStore([])
            self.store_error = str(error)
            QMessageBox.critical(self, "Persona data could not be loaded", self.store_error)

        self._components = {component.id: component for component in packages.all_components()}
        self._item_by_id: dict[str, QListWidgetItem] = {}
        self._loading = False
        self._dirty = False
        self._selected_persona_id: str | None = None

        selector_row = QHBoxLayout()
        selector_row.addWidget(QLabel("Saved persona:"))
        self.persona_combo = QComboBox()
        self.persona_combo.addItem("New persona", None)
        for persona in self.store.personas:
            self.persona_combo.addItem(persona.name, persona.id)
        selector_row.addWidget(self.persona_combo, 1)
        layout.addLayout(selector_row)

        name_row = QHBoxLayout()
        name_row.addWidget(QLabel("Name:"))
        self.name_edit = QLineEdit()
        self.name_edit.setPlaceholderText("e.g. Gaming + Streaming")
        name_row.addWidget(self.name_edit, 1)
        layout.addLayout(name_row)

        self.components_list = QListWidget()
        for group_name, components in packages.PERSONA_COMPONENT_GROUPS.items():
            for component in components:
                item = QListWidgetItem(f"{group_name} — {component.name}")
                item.setData(Qt.ItemDataRole.UserRole, component.id)
                item.setToolTip(component.description)
                item.setFlags(item.flags() | Qt.ItemFlag.ItemIsUserCheckable)
                item.setCheckState(Qt.CheckState.Unchecked)
                self.components_list.addItem(item)
                self._item_by_id[component.id] = item
        self.components_list.itemChanged.connect(self._mark_dirty)
        layout.addWidget(self.components_list, 1)

        self.active_label = QLabel(self._active_text())
        self.active_label.setObjectName("Muted")
        layout.addWidget(self.active_label)

        button_row = QHBoxLayout()
        self.save_button = QPushButton("Save Persona")
        self.save_button.clicked.connect(self._save_persona)
        button_row.addWidget(self.save_button)
        self.delete_button = QPushButton("Delete Persona")
        self.delete_button.clicked.connect(self._delete_persona)
        button_row.addWidget(self.delete_button)
        button_row.addStretch()
        self.apply_button = QPushButton("Preview && Apply")
        self.apply_button.setObjectName("Primary")
        self.apply_button.clicked.connect(self._apply_persona)
        button_row.addWidget(self.apply_button)
        layout.addLayout(button_row)

        self.persona_combo.currentIndexChanged.connect(self._select_persona)
        self.name_edit.textChanged.connect(self._mark_dirty)
        self._select_persona(0)
        if self.store_error:
            self.save_button.setEnabled(False)
            self.delete_button.setEnabled(False)
            self.apply_button.setEnabled(False)
            self.persona_combo.setEnabled(False)

    def _active_text(self) -> str:
        system_active = state.read_active_persona()
        if system_active and isinstance(system_active.get("name"), str):
            exists_for_user = any(
                persona.id == system_active.get("id")
                for persona in self.store.personas
            )
            suffix = "" if exists_for_user else " (workflow definition is unavailable for this user)"
            return f"Currently active: {system_active['name']}{suffix}"
        active = next(
            (persona for persona in self.store.personas
             if persona.id == self.store.active_persona_id),
            None,
        )
        return f"Currently active: {active.name}" if active else "No active persona recorded yet."

    def _mark_dirty(self, *_):
        if not self._loading:
            self._dirty = True

    def _select_persona(self, index: int):
        if self._dirty:
            answer = QMessageBox.question(
                self,
                "Discard unsaved changes?",
                "Changing personas will discard your unsaved edits.",
                QMessageBox.StandardButton.Discard | QMessageBox.StandardButton.Cancel,
                QMessageBox.StandardButton.Cancel,
            )
            if answer != QMessageBox.StandardButton.Discard:
                self.persona_combo.blockSignals(True)
                previous = next(
                    (i for i in range(self.persona_combo.count())
                     if self.persona_combo.itemData(i) == self._selected_persona_id),
                    0,
                )
                self.persona_combo.setCurrentIndex(previous)
                self.persona_combo.blockSignals(False)
                return

        persona_id = self.persona_combo.itemData(index)
        persona = next(
            (item for item in self.store.personas if item.id == persona_id),
            None,
        )
        self._loading = True
        self._selected_persona_id = persona.id if persona else None
        self.name_edit.setText(persona.name if persona else "")
        for component_id, item in self._item_by_id.items():
            checked = bool(persona and component_id in persona.component_ids)
            item.setCheckState(Qt.CheckState.Checked if checked else Qt.CheckState.Unchecked)
        self._loading = False
        self._dirty = False
        self.delete_button.setEnabled(persona is not None and not self.store_error)

    def _selected_component_ids(self) -> list[str]:
        return [
            component_id for component_id, item in self._item_by_id.items()
            if item.checkState() == Qt.CheckState.Checked
        ]

    def _save_persona(self):
        name = self.name_edit.text().strip()
        if not name:
            QMessageBox.warning(self, "Persona name required", "Enter a name before saving.")
            return
        component_ids = self._selected_component_ids()
        if not component_ids:
            QMessageBox.warning(
                self, "Persona is empty", "Select at least one component before saving."
            )
            return
        duplicate = next(
            (persona for persona in self.store.personas
             if persona.name.casefold() == name.casefold()
             and persona.id != self._selected_persona_id),
            None,
        )
        if duplicate:
            QMessageBox.warning(
                self, "Persona name already exists",
                "Choose a different name or select the existing persona to update it.",
            )
            return

        persona_id = self._selected_persona_id or str(uuid.uuid4())
        updated = persona_store.Persona(persona_id, name, component_ids)
        personas = [persona for persona in self.store.personas if persona.id != persona_id]
        personas.append(updated)
        updated_store = persona_store.PersonaStore(personas, self.store.active_persona_id)
        try:
            persona_store.save(updated_store)
        except OSError as error:
            QMessageBox.critical(self, "Could not save persona", str(error))
            return
        self.store = updated_store

        self._loading = True
        self.persona_combo.blockSignals(True)
        self.persona_combo.clear()
        self.persona_combo.addItem("New persona", None)
        for persona in self.store.personas:
            self.persona_combo.addItem(persona.name, persona.id)
        selected = next(
            (i for i in range(self.persona_combo.count())
             if self.persona_combo.itemData(i) == persona_id),
            0,
        )
        self.persona_combo.setCurrentIndex(selected)
        self.persona_combo.blockSignals(False)
        self._loading = False
        self._selected_persona_id = persona_id
        self._dirty = False
        self.delete_button.setEnabled(True)
        self.active_label.setText(self._active_text())

    def _delete_persona(self):
        if not self._selected_persona_id:
            return
        persona = next(
            (item for item in self.store.personas if item.id == self._selected_persona_id),
            None,
        )
        if not persona:
            return
        answer = QMessageBox.question(
            self, "Delete persona", f"Delete “{persona.name}”?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if answer != QMessageBox.StandardButton.Yes:
            return

        personas = [
            item for item in self.store.personas if item.id != persona.id
        ]
        active_id = self.store.active_persona_id
        if self.store.active_persona_id == persona.id:
            active_id = None
        updated_store = persona_store.PersonaStore(personas, active_id)
        try:
            persona_store.save(updated_store)
        except OSError as error:
            QMessageBox.critical(self, "Could not delete persona", str(error))
            return
        self.store = updated_store
        self._loading = True
        self.persona_combo.blockSignals(True)
        self.persona_combo.removeItem(self.persona_combo.currentIndex())
        self.persona_combo.blockSignals(False)
        self._loading = False
        self._selected_persona_id = None
        self._dirty = False
        self._select_persona(self.persona_combo.currentIndex())
        self.active_label.setText(self._active_text())

    def _apply_persona(self):
        if self._dirty:
            QMessageBox.warning(
                self, "Save changes first",
                "Save this persona before applying it so the active workflow is recorded.",
            )
            return
        persona = next(
            (item for item in self.store.personas
             if item.id == self._selected_persona_id),
            None,
        )
        if not persona:
            QMessageBox.warning(self, "Select a saved persona", "Save and select a persona first.")
            return

        selected = [
            self._components[component_id]
            for component_id in persona.component_ids
            if component_id in self._components
        ]
        if not selected:
            QMessageBox.warning(
                self, "Persona has no available components",
                "This persona only contains components that are no longer available.",
            )
            return

        active_persona = {
            "id": persona.id,
            "name": persona.name,
            "component_ids": [component.id for component in selected],
        }
        plan = actions.build_plan(selected, active_persona=active_persona)
        confirm_and_apply(self, plan, on_finished=self._apply_finished)

    def _apply_finished(self, ok: bool):
        if not ok:
            return
        try:
            self.store = persona_store.load()
        except (OSError, ValueError) as error:
            QMessageBox.critical(self, "Could not reload personas", str(error))
            return
        self.active_label.setText(self._active_text())
