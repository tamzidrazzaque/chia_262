"""Validate bounded coefficient profiles for the Saturn GCC memory model."""
from __future__ import annotations

import json
import re
from pathlib import Path

SCHEMA = "saturn-gcc-memory-cost-profile-v1"
SCHEMA_V2 = "saturn-gcc-memory-cost-profile-v2"
TARGET_TUNE = "saturn-refv256d128"
PARAMS_V1 = {
    "indexed_setup_per_vector_op": "riscv-saturn-indexed-setup-per-vector-op-cost",
    "direct_strided_issue": "riscv-saturn-direct-strided-issue-cost",
    "direct_strided_request": "riscv-saturn-direct-strided-request-cost",
    "direct_strided_entry": "riscv-saturn-direct-strided-entry-cost",
}
PARAMS_V2 = {
    **PARAMS_V1,
    "direct_strided_store_request": "riscv-saturn-direct-strided-store-request-cost",
}
# Keep the v1 public alias stable for scripts that imported PARAMS directly.
PARAMS = PARAMS_V1
DEFAULTS = {"indexed_setup_per_vector_op": 1, "direct_strided_issue": 0,
            "direct_strided_request": 1, "direct_strided_entry": 0,
            "direct_strided_store_request": 1}
LEGACY_COEFFICIENTS = frozenset(PARAMS_V1) - {"direct_strided_entry"}


def validate_profile(value: object) -> dict:
    """Validate profile identity and integer GCC cost multipliers."""
    if not isinstance(value, dict) or set(value) != {
        "schema", "profile_id", "target_tune", "coefficients"
    }:
        raise ValueError("profile must contain exactly schema, profile_id, target_tune, coefficients")
    schema = value["schema"]
    if schema not in (SCHEMA, SCHEMA_V2):
        raise ValueError(f"unsupported profile schema: {value['schema']!r}")
    profile_id = value["profile_id"]
    if not isinstance(profile_id, str) or not re.fullmatch(r"[a-z0-9][a-z0-9._-]{0,63}", profile_id):
        raise ValueError("profile_id must be a 1-64 character lowercase slug")
    if value["target_tune"] != TARGET_TUNE:
        raise ValueError(f"profile target_tune must be {TARGET_TUNE!r}")
    coefficients = value["coefficients"]
    if not isinstance(coefficients, dict):
        raise ValueError("coefficients must be an object")
    if schema == SCHEMA:
        valid_sets = (LEGACY_COEFFICIENTS, set(PARAMS_V1))
        defaults = {key: DEFAULTS[key] for key in PARAMS_V1}
        if set(coefficients) not in valid_sets:
            raise ValueError("v1 coefficients must contain all v1 fields; "
                             "direct_strided_entry may be omitted for legacy profiles")
    else:
        defaults = DEFAULTS
        if set(coefficients) != set(PARAMS_V2):
            raise ValueError("v2 coefficients must contain all five memory profile fields")
    for name, coefficient in coefficients.items():
        if type(coefficient) is not int or not 0 <= coefficient <= 64:
            raise ValueError(f"{name} must be an integer GCC cost multiplier from 0 through 64")
    normalized = dict(value)
    normalized["coefficients"] = {**defaults, **coefficients}
    return normalized


def load_profile(path: str | Path) -> dict:
    """Read and validate a profile JSON file."""
    return validate_profile(json.loads(Path(path).read_text()))


def gcc_param_args(profile: dict, tune: str) -> list[str]:
    """Render profile parameters, refusing accidental use on ordinary Rocket."""
    profile = validate_profile(profile)
    if tune != profile["target_tune"]:
        raise ValueError(f"profile is Saturn-only and requires -mtune={profile['target_tune']}")
    params = PARAMS_V2 if profile["schema"] == SCHEMA_V2 else PARAMS_V1
    return [f"--param={params[name]}={profile['coefficients'][name]}" for name in params]
