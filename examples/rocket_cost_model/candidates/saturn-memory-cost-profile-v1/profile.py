"""Validate bounded coefficient profiles for the Saturn GCC memory model."""
from __future__ import annotations

import json
import re
from pathlib import Path

SCHEMA = "saturn-gcc-memory-cost-profile-v1"
TARGET_TUNE = "saturn-refv256d128"
PARAMS = {
    "indexed_setup_per_vector_op": "riscv-saturn-indexed-setup-per-vector-op-cost",
    "direct_strided_issue": "riscv-saturn-direct-strided-issue-cost",
    "direct_strided_request": "riscv-saturn-direct-strided-request-cost",
    "direct_strided_entry": "riscv-saturn-direct-strided-entry-cost",
}
DEFAULTS = {"indexed_setup_per_vector_op": 1, "direct_strided_issue": 0,
            "direct_strided_request": 1, "direct_strided_entry": 0}
LEGACY_COEFFICIENTS = frozenset(PARAMS) - {"direct_strided_entry"}


def validate_profile(value: object) -> dict:
    """Validate profile identity and integer GCC cost multipliers."""
    if not isinstance(value, dict) or set(value) != {
        "schema", "profile_id", "target_tune", "coefficients"
    }:
        raise ValueError("profile must contain exactly schema, profile_id, target_tune, coefficients")
    if value["schema"] != SCHEMA:
        raise ValueError(f"unsupported profile schema: {value['schema']!r}")
    profile_id = value["profile_id"]
    if not isinstance(profile_id, str) or not re.fullmatch(r"[a-z0-9][a-z0-9._-]{0,63}", profile_id):
        raise ValueError("profile_id must be a 1-64 character lowercase slug")
    if value["target_tune"] != TARGET_TUNE:
        raise ValueError(f"profile target_tune must be {TARGET_TUNE!r}")
    coefficients = value["coefficients"]
    if not isinstance(coefficients, dict) or set(coefficients) not in (
            LEGACY_COEFFICIENTS, set(PARAMS)):
        raise ValueError("coefficients must contain all memory profile fields; "
                         "direct_strided_entry may be omitted for legacy profiles")
    for name, coefficient in coefficients.items():
        if type(coefficient) is not int or not 0 <= coefficient <= 64:
            raise ValueError(f"{name} must be an integer GCC cost multiplier from 0 through 64")
    normalized = dict(value)
    normalized["coefficients"] = {**DEFAULTS, **coefficients}
    return normalized


def load_profile(path: str | Path) -> dict:
    """Read and validate a profile JSON file."""
    return validate_profile(json.loads(Path(path).read_text()))


def gcc_param_args(profile: dict, tune: str) -> list[str]:
    """Render profile parameters, refusing accidental use on ordinary Rocket."""
    profile = validate_profile(profile)
    if tune != profile["target_tune"]:
        raise ValueError(f"profile is Saturn-only and requires -mtune={profile['target_tune']}")
    return [f"--param={PARAMS[name]}={profile['coefficients'][name]}" for name in PARAMS]
