"""Versioned vehicle taxonomy loading and validation."""

from __future__ import annotations

from dataclasses import dataclass
import hashlib
from pathlib import Path
from typing import Any

import yaml


class TaxonomyError(ValueError):
    """Raised when a taxonomy is malformed or a label is incompatible."""


@dataclass(frozen=True)
class VehicleTaxonomy:
    schema_version: str
    taxonomy_id: str
    taxonomy_version: str
    parents: dict[str, tuple[str, ...]]
    parent_aliases: dict[str, str]
    color_aliases: dict[str, str]
    colors: tuple[str, ...]
    unknown_label: str = "unknown"
    source_path: Path | None = None
    source_sha256: str | None = None

    @classmethod
    def load(cls, path: str | Path) -> "VehicleTaxonomy":
        source = Path(path).resolve()
        if not source.is_file():
            raise TaxonomyError(f"taxonomy file does not exist: {source}")
        raw = yaml.safe_load(source.read_text(encoding="utf-8")) or {}
        if not isinstance(raw, dict):
            raise TaxonomyError("taxonomy root must be a mapping")
        schema_version = str(raw.get("schema_version", "")).strip()
        taxonomy_id = str(raw.get("taxonomy_id", "")).strip()
        taxonomy_version = str(raw.get("taxonomy_version", "")).strip()
        if schema_version != "taxonomy.v1":
            raise TaxonomyError("schema_version must be taxonomy.v1")
        if not taxonomy_id or not taxonomy_version:
            raise TaxonomyError("taxonomy_id and taxonomy_version are required")
        raw_parents = raw.get("parents")
        if not isinstance(raw_parents, dict) or not raw_parents:
            raise TaxonomyError("parents must be a non-empty mapping")
        parents: dict[str, tuple[str, ...]] = {}
        for parent, config in raw_parents.items():
            name = cls._label(parent, "parent")
            config = config or {}
            if not isinstance(config, dict):
                raise TaxonomyError(f"parent config must be a mapping: {name}")
            subtypes = tuple(cls._label(item, "subtype") for item in config.get("subtypes", []))
            if len(set(subtypes)) != len(subtypes):
                raise TaxonomyError(f"duplicate subtype in parent: {name}")
            parents[name] = subtypes
        parent_aliases = cls._aliases(raw.get("parent_aliases", {}), parents, "parent")
        color_aliases = {str(key).strip().casefold(): cls._label(value, "color") for key, value in (raw.get("color_aliases") or {}).items()}
        colors = tuple(cls._label(item, "color") for item in raw.get("colors", []))
        if not colors or "unknown" not in colors:
            raise TaxonomyError("colors must include unknown")
        unknown_label = str((raw.get("unknown_policy") or {}).get("label", "unknown")).strip()
        if unknown_label not in parents:
            raise TaxonomyError("unknown policy label must be a parent class")
        return cls(
            schema_version=schema_version,
            taxonomy_id=taxonomy_id,
            taxonomy_version=taxonomy_version,
            parents=parents,
            parent_aliases=parent_aliases,
            color_aliases=color_aliases,
            colors=colors,
            unknown_label=unknown_label,
            source_path=source,
            source_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),
        )

    @staticmethod
    def _label(value: Any, kind: str) -> str:
        text = str(value).strip()
        if not text:
            raise TaxonomyError(f"{kind} labels must not be empty")
        return text

    @classmethod
    def _aliases(cls, raw: Any, parents: dict[str, tuple[str, ...]], kind: str) -> dict[str, str]:
        if not isinstance(raw, dict):
            raise TaxonomyError(f"{kind}_aliases must be a mapping")
        aliases: dict[str, str] = {}
        canonical = set(parents)
        for key, value in raw.items():
            source = cls._label(key, "alias").casefold()
            target = cls._label(value, kind)
            if target not in canonical:
                raise TaxonomyError(f"alias target is not canonical: {target}")
            if source in canonical and source != target.casefold():
                raise TaxonomyError(f"canonical label cannot be remapped: {key}")
            if source in aliases and aliases[source] != target:
                raise TaxonomyError(f"duplicate alias mapping: {key}")
            aliases[source] = target
        return aliases

    def canonicalize_parent(self, value: str | None) -> str:
        text = str(value or self.unknown_label).strip().casefold()
        for parent in self.parents:
            if parent.casefold() == text:
                return parent
        return self.parent_aliases.get(text, self.unknown_label)

    def canonicalize_subtype(self, parent: str, value: str | None) -> str:
        if value is None or not str(value).strip():
            return self.unknown_label
        text = str(value).strip().casefold()
        parent = self.canonicalize_parent(parent)
        for subtype in self.parents.get(parent, ()):
            if subtype.casefold() == text:
                return subtype
        return self.unknown_label

    def canonicalize_color(self, value: str | None) -> str:
        text = str(value or self.unknown_label).strip().casefold()
        for color in self.colors:
            if color.casefold() == text:
                return color
        return self.color_aliases.get(text, self.unknown_label)

    def parent_for_subtype(self, subtype: str | None) -> str | None:
        text = str(subtype or "").strip().casefold()
        for parent, values in self.parents.items():
            if any(item.casefold() == text for item in values):
                return parent
        return None

    def validate_labels(self, parent: str, subtype: str | None = None, color: str | None = None) -> list[str]:
        errors: list[str] = []
        canonical_parent = self.canonicalize_parent(parent)
        if canonical_parent == self.unknown_label and str(parent).strip().casefold() not in {"", "unknown"}:
            errors.append(f"unknown parent class: {parent}")
        if subtype not in (None, "", "unknown", "not_annotated", "not_visible"):
            if self.canonicalize_subtype(canonical_parent, subtype) == self.unknown_label:
                errors.append(f"subtype is incompatible with parent {canonical_parent}: {subtype}")
        if color not in (None, "", "unknown", "not_annotated", "not_visible"):
            if self.canonicalize_color(color) == self.unknown_label:
                errors.append(f"unknown color: {color}")
        return errors
