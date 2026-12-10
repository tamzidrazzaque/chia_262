"""CORE <-> TARGETS seam: the target package's arch files, evaluators, edit backends and candidate sources load through the core registries."""
import tempfile
from pathlib import Path

import pytest

from uloop import registry
from uloop.config import load_arch
from uloop.interfaces import ProposalContext
from uloop.provenance.labels import allowed_labels

T = Path(__file__).resolve().parents[2] / "targets" / "uloop_targets"
pytestmark = pytest.mark.skipif(not T.exists(), reason="targets package not present")


@pytest.fixture(scope="module", autouse=True)
def plugins():
    registry.load_plugins([])


@pytest.mark.parametrize("name", ["megaboom", "rocket", "saturn"])
def test_target_archs_load_in_core_loader(name):
    a = load_arch(T / "archs" / f"{name}.yaml")
    assert a.id == name and len(a.knobs.knobs) > 10
    assert all(e.label in allowed_labels() for e in a.evaluators if e.enabled)


def test_every_enabled_evaluator_and_edit_backend_is_registered_and_label_consistent():
    a = load_arch(T / "archs" / "megaboom.yaml")
    for spec in a.evaluators:
        if spec.enabled:
            ev = registry.EVALUATORS.create(spec.kind, a, spec, tempfile.mkdtemp())
            assert ev.label == spec.label
    assert {k.edit_backend for k in a.knobs.knobs if k.available} <= set(registry.EDIT_BACKENDS.names())


def test_anish_source_proposals_are_valid_core_assignments():
    a = load_arch(T / "archs" / "megaboom.yaml")
    ctx = ProposalContext(arch=a, bench="exchange2", knobs=a.knobs.enabled(None), features={}, history=[],
                          anchor={"assignment": {}, "ratio": 1.0}, budget_left={}, seen_binary_sha256=frozenset())
    out = registry.SOURCES.create("anish", a).candidates(ctx, 3)
    assert out and all(a.knobs.validate_assignment(p.knob_assignment) == [] for p in out)


def test_llm_client_is_tool_free_cli():
    pytest.importorskip("mcp.server.fastmcp")
    from uloop.proposers.llm import default_client_factory
    c = default_client_factory("claude-sonnet-4-6", tempfile.mkdtemp())
    assert c.backend == "cli" and c.extra_cli_args[:2] == ["--tools", ""] and "--strict-mcp-config" in c.extra_cli_args
