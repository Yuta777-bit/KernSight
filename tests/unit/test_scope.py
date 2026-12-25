from datetime import UTC, datetime
from pathlib import Path

import pytest

from kernsight.core.scope import Evidence, Policy

policy = Policy.load(Path(__file__).parents[2] / "examples/scope.txt")


@pytest.mark.parametrize(
    "host", ["Example.ORG.", "a.b.example.org", "192.0.2.255", "2001:DB8::1"]
)
def test_accept(host):
    assert policy.decide(host).allowed
    assert not Policy.parse("").decide(host).allowed


@pytest.mark.parametrize(
    "host",
    [
        "badexample.org",
        "example.org.net",
        "192.0.3.0",
        "private.EXAMPLE.org.",
        "2001:db9::1",
        "https://example.org",
    ],
)
def test_deny(host):
    assert not policy.decide(host).allowed


@pytest.mark.parametrize(
    "rule",
    [
        "*.192.0.2.1",
        "*example.org",
        "-a.test",
        "a-.test",
        "a..test",
        "a.test..",
        "x_test.org",
        "1.2.3.999",
        "010.0.0.1",
        "0x7f.0x1",
        "a.test:80",
        "192.0.2.1/24",
        "192.0.2.0/025",
        "::/129",
        "fe80::1%3",
        "fe80::%3/10",
        "# exclude:",
        "# Exclude: example.org",
        "a" * 64 + ".test",
        "é.test",
    ],
)
def test_bad_rules(rule):
    with pytest.raises(ValueError, match="line 2"):
        Policy.parse("example.org\n" + rule)


def test_boundaries():
    assert not Policy.parse("*.example.org").decide("example.org").allowed
    assert not Policy.parse("example.org").decide("a.example.org").allowed
    assert (
        Policy.parse("# exclude: *.example.org\na.example.org")
        .decide("a.example.org")
        .reason
        == "excluded"
    )
    assert Policy.parse("::1").decide("0::1").allowed
    assert (
        not Policy.parse("192.0.2.1\n# exclude: 192.0.2.0/24")
        .decide("192.0.2.1")
        .allowed
    )


@pytest.mark.parametrize(
    "addresses,cnames,allowed",
    [
        (("192.0.2.1",), ("alias.example.org",), True),
        (("192.0.2.1", "198.51.100.1"), (), False),
        ((), ("alias.example.org", "private.example.org"), False),
        (("example.org",), (), False),
        ((), ("192.0.2.1",), False),
    ],
)
def test_evidence(addresses, cnames, allowed):
    now = datetime.now(UTC)
    evidence = Evidence(
        source="fixture", observed_at=now, addresses=addresses, cnames=cnames
    )
    result = policy.decide("example.org", evidence)
    assert result.allowed is allowed
    assert (
        result.potentially_stale
        and result.observed_at == now
        and result.source == "fixture"
    )


def test_invalid_metadata():
    with pytest.raises(ValueError):
        Evidence(source=" ", observed_at=datetime(2020, 1, 1))
