"""Built-in Griffin Persona presets and their component selections."""

from __future__ import annotations

from . import packages
from .packages import Component

PRESET_ORDER = ("Gaming", "Streaming", "Production", "General", "Developer")

PRESET_DESCRIPTIONS = {
    "Gaming": "Games, Proton/Wine compatibility, game launchers, performance tools, and emulation.",
    "Streaming": "OBS, audio tools, and hardware-specific graphics support for streaming.",
    "Production": "Video, image, 3D, and audio creation tools.",
    "General": "Everyday browser, media playback, and Flatpak essentials.",
    "Developer": "Version control, build tools, Python, Node.js, and command-line essentials.",
}

_GPU_BASE_COMPONENTS = {
    "nvidia": ("nv_driver", "nv_vulkan"),
    "amd": ("amd_mesa", "amd_firmware"),
    "intel": ("intel_mesa", "intel_media"),
}
_GPU_GAMING_COMPONENTS = {
    "nvidia": ("nv_vulkan32",),
    "amd": ("amd_vulkan32",),
    "intel": ("intel_vulkan32",),
}
_GPU_CREATION_COMPONENTS = {
    "nvidia": ("nv_nvenc",),
}

_PRESET_COMPONENT_IDS = {
    "Gaming": tuple(
        component.id
        for group in (
            packages.WIN_CORE,
            packages.WIN_RUNNERS,
            packages.WIN_RUNTIME_RECOMMENDED,
            packages.WIN_LAUNCHERS,
            packages.GAMING_COMPONENTS,
            packages.RETRO_EMULATION_COMPONENTS,
        )
        for component in group
        if component.recommended
    ) + ("au_pipewire", "au_wireplumber", "au_bt_codecs", "au_pavucontrol", "au_latency_preset"),
    "Streaming": ("cr_obs", "au_pipewire", "au_wireplumber", "au_bt_codecs",
                  "au_easyeffects", "au_pavucontrol"),
    "Production": tuple(component.id for component in packages.CREATIVE_COMPONENTS
                        if component.recommended)
    + ("au_pipewire", "au_wireplumber", "au_jack", "au_bt_codecs", "au_pavucontrol"),
    "General": tuple(component.id for component in packages.GENERAL_COMPONENTS
                     if component.recommended),
    "Developer": tuple(component.id for component in packages.DEV_COMPONENTS
                       if component.recommended) + ("dev_python", "dev_node"),
}

_COMPONENTS = {component.id: component for component in packages.all_components()}


def resolve_components(
    selected_presets: list[str] | tuple[str, ...],
    gpu_vendors: list[str] | tuple[str, ...],
) -> list[Component]:
    """Return the deduplicated preset components, using only detected GPU vendors."""
    unknown = set(selected_presets) - set(PRESET_ORDER)
    if unknown:
        raise ValueError(f"Unknown persona preset(s): {', '.join(sorted(unknown))}")

    vendors = set(gpu_vendors) & set(_GPU_BASE_COMPONENTS)
    component_ids: list[str] = []
    for name in PRESET_ORDER:
        if name not in selected_presets:
            continue
        component_ids.extend(_PRESET_COMPONENT_IDS[name])
        for vendor in sorted(vendors):
            component_ids.extend(_GPU_BASE_COMPONENTS[vendor])
            if name == "Gaming":
                component_ids.extend(_GPU_GAMING_COMPONENTS[vendor])
            if name in ("Streaming", "Production"):
                component_ids.extend(_GPU_CREATION_COMPONENTS.get(vendor, ()))

    unique_ids = list(dict.fromkeys(component_ids))
    return [_COMPONENTS[component_id] for component_id in unique_ids]


def identity(selected_presets: list[str] | tuple[str, ...],
             components: list[Component]) -> dict:
    """Build the stable active-persona record for a preset or mixed selection."""
    names = [name for name in PRESET_ORDER if name in selected_presets]
    if not names:
        raise ValueError("Select at least one persona preset.")
    if len(names) == 1:
        persona_id = names[0].lower()
        persona_name = names[0]
    else:
        persona_id = "mixed-" + "-".join(name.lower() for name in names)
        persona_name = "Mixed (all presets)" if len(names) == len(PRESET_ORDER) else (
            "Mixed (" + " + ".join(names) + ")"
        )
    return {
        "id": persona_id,
        "name": persona_name,
        "preset_ids": [name.lower() for name in names],
        "component_ids": [component.id for component in components],
    }
