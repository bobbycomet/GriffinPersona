"""Built-in persona presets and mixed-preset application."""

from __future__ import annotations

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (
    QHBoxLayout, QLabel, QListWidget, QListWidgetItem, QMessageBox, QPushButton,
    QVBoxLayout, QWidget,
)

from .. import actions, detect, presets, state
from ..widgets import confirm_and_apply, section_subtitle, section_title


class PersonasPage(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.addWidget(section_title("Choose Your Persona"))
        layout.addWidget(section_subtitle(
            "Choose one preset, or combine any number of presets. Multiple selections "
            "create a Mixed persona; Griffin installs the matching apps and drivers."
        ))

        self._gpu_vendors = detect.primary_gpu_vendors()

        gpu_names = ", ".join(vendor.upper() for vendor in self._gpu_vendors
                              if vendor != "unknown")
        self.hardware_label = QLabel(
            f"Detected graphics: {gpu_names}" if gpu_names
            else "No supported graphics vendor detected; GPU driver packages will not be selected automatically."
        )
        self.hardware_label.setObjectName("Muted")
        layout.addWidget(self.hardware_label)

        content = QHBoxLayout()
        preset_column = QVBoxLayout()
        preset_column.addWidget(QLabel("Available presets"))
        self.preset_list = QListWidget()
        for name in presets.PRESET_ORDER:
            item = QListWidgetItem(name)
            item.setData(Qt.ItemDataRole.UserRole, name)
            item.setToolTip(presets.PRESET_DESCRIPTIONS[name])
            item.setFlags(item.flags() | Qt.ItemFlag.ItemIsUserCheckable)
            item.setCheckState(Qt.CheckState.Unchecked)
            self.preset_list.addItem(item)
        self.preset_list.itemChanged.connect(self._refresh_preview)
        preset_column.addWidget(self.preset_list, 1)
        content.addLayout(preset_column, 1)

        component_column = QVBoxLayout()
        self.selection_label = QLabel("Select a preset to preview its setup.")
        component_column.addWidget(self.selection_label)
        self.components_list = QListWidget()
        self.components_list.setSelectionMode(QListWidget.SelectionMode.NoSelection)
        component_column.addWidget(self.components_list, 1)
        content.addLayout(component_column, 2)
        layout.addLayout(content, 1)

        self.active_label = QLabel(self._active_text())
        self.active_label.setObjectName("Muted")
        layout.addWidget(self.active_label)

        button_row = QHBoxLayout()
        button_row.addStretch()
        self.apply_button = QPushButton("Preview && Apply")
        self.apply_button.setObjectName("Primary")
        self.apply_button.setEnabled(False)
        self.apply_button.clicked.connect(self._apply_persona)
        button_row.addWidget(self.apply_button)
        layout.addLayout(button_row)

    def _selected_presets(self) -> list[str]:
        return [
            item.data(Qt.ItemDataRole.UserRole)
            for index in range(self.preset_list.count())
            if (item := self.preset_list.item(index)).checkState() == Qt.CheckState.Checked
        ]

    def _active_text(self) -> str:
        active = state.read_active_persona()
        if active and isinstance(active.get("name"), str):
            return f"Currently active: {active['name']}"
        return "No active persona recorded yet."

    def _refresh_preview(self, *_):
        names = self._selected_presets()
        components = presets.resolve_components(names, self._gpu_vendors)
        self.components_list.clear()
        for component in components:
            item = QListWidgetItem(component.name)
            item.setToolTip(component.description)
            self.components_list.addItem(item)

        self.apply_button.setEnabled(bool(names))
        if not names:
            self.selection_label.setText("Select a preset to preview its setup.")
        elif len(names) == 1:
            self.selection_label.setText(f"{names[0]} installs:")
        elif len(names) == len(presets.PRESET_ORDER):
            self.selection_label.setText("Mixed (all presets) installs:")
        else:
            self.selection_label.setText(f"Mixed ({' + '.join(names)}) installs:")

    def _apply_persona(self):
        names = self._selected_presets()
        if not names:
            QMessageBox.warning(self, "Select a persona", "Choose at least one preset.")
            return

        selected = presets.resolve_components(names, self._gpu_vendors)
        active_persona = presets.identity(names, selected)
        plan = actions.build_plan(selected, active_persona=active_persona)
        confirm_and_apply(self, plan, on_finished=self._apply_finished)

    def _apply_finished(self, ok: bool):
        if ok:
            self.active_label.setText(self._active_text())
