"""Bounded YAML parsing with workspace-relative paths."""

from pathlib import Path, PureWindowsPath
from typing import Literal

import yaml
from pydantic import BaseModel, ConfigDict, Field, ValidationError, field_validator


class Strict(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid", frozen=True)


class Application(Strict):
    offline: bool
    concurrency: int = Field(ge=1, le=8)
    resume: bool
    logging_level: Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"]
    import_formats: list[Literal["json", "jsonl", "csv", "txt"]] = Field(min_length=1)

    @field_validator("offline")
    @classmethod
    def require_offline(cls, value):
        if not value:
            raise ValueError("offline mode is required")
        return value

    @field_validator("import_formats")
    @classmethod
    def unique(cls, value):
        if len(value) != len(set(value)):
            raise ValueError("duplicate format")
        return value


class Paths(Strict):
    scope: str
    database: str
    reports: str
    screenshots: str


class Backup(Strict):
    enabled: bool
    directory: str


class UI(Strict):
    theme: Literal["crimson"]
    sidebar_collapsed: bool
    page_size: int = Field(ge=1, le=500)


class Config(Strict):
    application: Application
    paths: Paths
    backup: Backup
    ui: UI


def resolve_local(root: Path, name: str) -> Path:
    for part in name.split("/"):
        if (
            not part
            or part != part.strip()
            or part.endswith(".")
            or not part.isprintable()
            or any(c in part for c in '\\:*?"<>|')
            or PureWindowsPath(part).is_reserved()
        ):
            raise ValueError("expected a safe relative path with forward slashes")
    path = (root / name).resolve()
    if not path.is_relative_to(root) or path == root:
        raise ValueError("path escapes configuration directory")
    return path


class Loader(yaml.SafeLoader):
    def construct_yaml_bool(self, node):
        if node.value not in ("true", "false"):
            raise ValueError("use true or false for boolean settings")
        return node.value == "true"

    def construct_mapping(self, node, deep=False):
        mapping = super().construct_mapping(node, deep)
        if len(mapping) != len(node.value):
            raise ValueError("duplicate YAML key")
        return mapping


Loader.add_constructor("tag:yaml.org,2002:bool", Loader.construct_yaml_bool)


def load_config(file: Path) -> Config:
    try:
        with file.open("rb") as stream:
            data = stream.read(65537)
        if len(data) > 65536:
            raise ValueError("configuration exceeds 64 KiB")
        depth = 0
        for event in yaml.parse(data, Loader=Loader):
            if getattr(event, "anchor", None) or getattr(event, "tag", None):
                raise ValueError("YAML anchors, aliases and explicit tags are disabled")
            if isinstance(event, yaml.events.CollectionStartEvent):
                depth += 1
                if depth > 8:
                    raise ValueError("configuration nested too deeply")
            if isinstance(event, yaml.events.CollectionEndEvent):
                depth -= 1
        config = Config.model_validate(yaml.load(data, Loader=Loader))
        root = file.resolve().parent
        locations = [
            resolve_local(root, name)
            for name in (*config.paths.model_dump().values(), config.backup.directory)
        ]
        if len(set(locations + [file.resolve()])) != 6:
            raise ValueError("configuration paths must be distinct")
        return config
    except ValidationError as exc:
        error = exc.errors(include_input=False)[0]
        field = ".".join(map(str, error["loc"]))
        raise ValueError(f"invalid configuration {field}: {error['msg']}") from exc
    except (OSError, RuntimeError, yaml.YAMLError, ValueError, OverflowError) as exc:
        raise ValueError(f"cannot load {file.name}: {exc}") from exc
