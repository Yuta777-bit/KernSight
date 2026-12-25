"""Pure policy decisions. No DNS resolution or persistent writes."""

import re
from dataclasses import dataclass
from datetime import datetime
from ipaddress import IPv4Network, IPv6Network, ip_address, ip_network
from pathlib import Path

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, field_validator


def normalize(value: str) -> str:
    if not isinstance(value, str) or not value.isascii() or "%" in value:
        raise ValueError("expected an ASCII host or unscoped IP")
    try:
        return str(ip_address(value))
    except ValueError:
        pass
    name = value.lower().removesuffix(".")
    labels = name.split(".")
    if (
        len(name) > 253
        or len(labels) < 2
        or labels[-1].isdigit()
        or all(re.fullmatch(r"(?:0x[0-9a-f]+|\d+)", x) for x in labels)
        or any(
            not re.fullmatch(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?", x) for x in labels
        )
    ):
        raise ValueError("malformed domain or IP")
    return name


@dataclass(frozen=True)
class Rule:
    exclude: bool
    target: str | IPv4Network | IPv6Network
    wildcard: bool = False

    def matches(self, host, address):
        if isinstance(self.target, str):
            return (
                host.endswith("." + self.target)
                if self.wildcard
                else host == self.target
            )
        return address is not None and address in self.target


def parse_rule(raw, exclude):
    if "/" in raw:
        if "%" in raw or not re.fullmatch(r"[^/]+/(?:0|[1-9][0-9]{0,2})", raw):
            raise ValueError("invalid CIDR prefix")
        return Rule(exclude, ip_network(raw, strict=True))
    wildcard = raw.startswith("*.")
    target = normalize(raw.removeprefix("*."))
    if wildcard and (":" in target or target.split(".")[-1].isdigit()):
        raise ValueError("wildcards require a domain")
    return Rule(exclude, target, wildcard)


class Evidence(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid", frozen=True)
    source: str = Field(min_length=1, max_length=256)
    observed_at: AwareDatetime
    addresses: tuple[str, ...] = ()
    cnames: tuple[str, ...] = ()

    @field_validator("source")
    @classmethod
    def check_source(cls, value):
        if not value.strip() or not value.isprintable():
            raise ValueError("missing or invalid source")
        return value


@dataclass(frozen=True)
class Decision:
    allowed: bool
    reason: str
    host: str | None = None
    field: str = "host"
    source: str | None = None
    observed_at: datetime | None = None
    potentially_stale: bool = False


@dataclass(frozen=True)
class Policy:
    rules: tuple[Rule, ...]

    @classmethod
    def load(cls, path: Path):
        return cls.parse(path.read_text(encoding="utf-8-sig"))

    @classmethod
    def parse(cls, text: str):
        rules = []
        for number, line in enumerate(text.split("\n"), 1):
            raw = line.strip(" \t\r")
            if not raw or raw.startswith("##"):
                continue
            exclude = raw.startswith("# exclude:")
            try:
                rules.append(
                    parse_rule(raw.removeprefix("# exclude:").strip(" \t"), exclude)
                )
            except ValueError as exc:
                raise ValueError(f"scope line {number}: {exc}") from exc
        return cls(tuple(rules))

    def decide(self, host: str, evidence: Evidence | None = None) -> Decision:
        metadata = (
            {}
            if evidence is None
            else {
                "source": evidence.source,
                "observed_at": evidence.observed_at,
                "potentially_stale": True,
            }
        )
        checks = [("host", host)]
        if evidence:
            checks.extend(("address", x) for x in evidence.addresses)
            checks.extend(("cname", x) for x in evidence.cnames)
        for field, raw in checks:
            try:
                name = normalize(raw)
                address = (
                    ip_address(name)
                    if ":" in name or name.split(".")[-1].isdigit()
                    else None
                )
                if (
                    field == "address"
                    and address is None
                    or field == "cname"
                    and address is not None
                ):
                    raise ValueError("wrong DNS record type")
            except ValueError as exc:
                return Decision(False, str(exc), field=field, **metadata)
            allowed = False
            for rule in self.rules:
                if rule.matches(name, address):
                    if rule.exclude:
                        return Decision(False, "excluded", name, field, **metadata)
                    allowed = True
            if not allowed:
                return Decision(
                    False, "no matching allow rule", name, field, **metadata
                )
        return Decision(True, "in scope", normalize(host), **metadata)
