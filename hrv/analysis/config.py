"""Настройки запуска HRV из файла TOML."""

import tomllib
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class PipelineConfig:
    """Расположение входных и выходных данных и список записей."""

    data_dir: Path
    output_dir: Path
    summary_name: str
    subjects: tuple[str, ...]

    @classmethod
    def from_toml(cls, path: Path) -> "PipelineConfig":
        """Читает TOML и разрешает относительные пути от каталога конфига."""
        with path.open("rb") as stream:
            settings = tomllib.load(stream)

        paths = []
        for field in ("data_dir", "output_dir", "summary_name"):
            value = settings.get(field)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{path}: параметр {field} должен быть непустой строкой.")
            paths.append(value)
        data_dir, output_dir, summary_name = paths

        subjects = _validate_subjects(settings.get("subjects"), path)
        if Path(summary_name).name != summary_name or summary_name in {".", ".."}:
            raise ValueError(f"{path}: summary_name должен содержать только имя файла.")
        return cls(path.parent / data_dir, path.parent / output_dir, summary_name, subjects)


def _validate_subjects(value: object, path: Path) -> tuple[str, ...]:
    """Проверяет, что список содержит непустые имена записей без каталогов."""
    error = f"{path}: subjects должен содержать имена записей без путей."
    if not isinstance(value, list) or not value:
        raise ValueError(error)
    for subject in value:
        if not isinstance(subject, str) or not subject.strip() or Path(subject).name != subject:
            raise ValueError(error)
    return tuple(value)
