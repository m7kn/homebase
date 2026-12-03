"""TOML configuration loader and defaults for homebase."""

from dataclasses import dataclass, field
from pathlib import Path
import tomllib

DEFAULT_CONFIG_PATH = Path.home() / ".config" / "homebase" / "config.toml"
VALID_THEMES = ("default", "solarized", "monochrome")


@dataclass(frozen=True)
class PlaceConfig:
    name: str
    path: str


@dataclass(frozen=True)
class GeneralConfig:
    language: str = "en"
    refresh_interval: float = 3.0
    default_category: int = 1
    show_system_mounts: bool = False
    theme: str = "default"


@dataclass(frozen=True)
class ExternalToolsConfig:
    file_manager: str = ""
    shell: str = ""


@dataclass(frozen=True)
class AppConfig:
    general: GeneralConfig = field(default_factory=GeneralConfig)
    external_tools: ExternalToolsConfig = field(default_factory=ExternalToolsConfig)
    places: tuple[PlaceConfig, ...] = field(default_factory=tuple)


def _clamp_category(value: object) -> int:
    if isinstance(value, int) and not isinstance(value, bool):
        return max(1, min(6, value))
    return 1


def _parse_refresh_interval(value: object) -> float:
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        return max(0.0, float(value))
    return 3.0


def load_config(config_path: str | Path | None = None) -> AppConfig:
    """Load configuration from TOML file, falling back to defaults if absent or invalid."""
    path = Path(config_path).expanduser() if config_path else DEFAULT_CONFIG_PATH
    if not path.is_file():
        return AppConfig()

    try:
        raw = tomllib.loads(path.read_text(encoding="utf-8"))
    except (OSError, tomllib.TOMLDecodeError):
        return AppConfig()

    if not isinstance(raw, dict):
        return AppConfig()

    gen_raw = raw.get("general", {})
    if not isinstance(gen_raw, dict):
        gen_raw = {}

    theme = str(gen_raw.get("theme", "default")).lower()
    if theme not in VALID_THEMES:
        theme = "default"

    general = GeneralConfig(
        language=str(gen_raw.get("language", "en")).lower(),
        refresh_interval=_parse_refresh_interval(gen_raw.get("refresh_interval", 3.0)),
        default_category=_clamp_category(gen_raw.get("default_category", 1)),
        show_system_mounts=bool(gen_raw.get("show_system_mounts", False)),
        theme=theme,
    )

    tools_raw = raw.get("external_tools", {})
    if not isinstance(tools_raw, dict):
        tools_raw = {}

    external_tools = ExternalToolsConfig(
        file_manager=str(tools_raw.get("file_manager", "")).strip(),
        shell=str(tools_raw.get("shell", "")).strip(),
    )

    places_raw = raw.get("places", [])
    places_list: list[PlaceConfig] = []
    if isinstance(places_raw, list):
        for entry in places_raw:
            if isinstance(entry, dict):
                name = str(entry.get("name", "")).strip()
                place_path = str(entry.get("path", "")).strip()
                if name and place_path:
                    places_list.append(PlaceConfig(name=name, path=place_path))

    return AppConfig(
        general=general,
        external_tools=external_tools,
        places=tuple(places_list),
    )
