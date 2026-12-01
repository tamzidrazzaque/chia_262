"""Standard-library validation for Saturn structural proposal records.

This validates the JSON Schema subset used by the checked-in Saturn proposal
schema. It does not build, publish, or dispatch a proposal.
"""

from __future__ import annotations

from datetime import datetime
import json
from pathlib import Path
import re
from typing import Any


SCHEMA_PATH = Path(__file__).with_name('saturn_structural_proposal.schema.json')


def _matches_type(value: Any, expected: str) -> bool:
    if expected == 'object':
        return isinstance(value, dict)
    if expected == 'array':
        return isinstance(value, list)
    if expected == 'string':
        return isinstance(value, str)
    if expected == 'integer':
        return isinstance(value, int) and not isinstance(value, bool)
    if expected == 'number':
        return isinstance(value, (int, float)) and not isinstance(value, bool)
    if expected == 'boolean':
        return isinstance(value, bool)
    if expected == 'null':
        return value is None
    return False


def _validate(value: Any, schema: dict, root: dict, path: str) -> None:
    ref = schema.get('$ref')
    if ref:
        prefix = '#/$defs/'
        if not ref.startswith(prefix):
            raise ValueError(f'{path}: unsupported schema reference {ref}')
        definition = root.get('$defs', {}).get(ref[len(prefix):])
        if not isinstance(definition, dict):
            raise ValueError(f'{path}: unresolved schema reference {ref}')
        _validate(value, definition, root, path)
        return

    if 'const' in schema and value != schema['const']:
        raise ValueError(f'{path}: expected constant {schema["const"]!r}')
    if 'enum' in schema and value not in schema['enum']:
        raise ValueError(f'{path}: value {value!r} is outside the allowed set')

    expected = schema.get('type')
    if expected is not None:
        allowed = [expected] if isinstance(expected, str) else expected
        if not any(_matches_type(value, item) for item in allowed):
            raise ValueError(f'{path}: expected type {expected!r}')

    if isinstance(value, dict):
        missing = set(schema.get('required', ())) - value.keys()
        if missing:
            raise ValueError(f'{path}: missing required fields {sorted(missing)}')
        properties = schema.get('properties', {})
        if schema.get('additionalProperties') is False:
            extra = value.keys() - properties.keys()
            if extra:
                raise ValueError(f'{path}: unexpected fields {sorted(extra)}')
        for key, item in value.items():
            if key in properties:
                _validate(item, properties[key], root, f'{path}.{key}')
    if isinstance(value, list):
        minimum = schema.get('minItems')
        if minimum is not None and len(value) < minimum:
            raise ValueError(f'{path}: requires at least {minimum} items')
        item_schema = schema.get('items')
        if item_schema:
            for i, item in enumerate(value):
                _validate(item, item_schema, root, f'{path}[{i}]')
    if isinstance(value, str):
        minimum = schema.get('minLength')
        if minimum is not None and len(value) < minimum:
            raise ValueError(f'{path}: string is shorter than {minimum} characters')
        pattern = schema.get('pattern')
        if pattern and re.fullmatch(pattern, value) is None:
            raise ValueError(f'{path}: string does not match {pattern!r}')
        if schema.get('format') == 'date-time':
            try:
                parsed = datetime.fromisoformat(value.replace('Z', '+00:00'))
            except ValueError as exc:
                raise ValueError(f'{path}: invalid ISO-8601 date-time') from exc
            if parsed.tzinfo is None:
                raise ValueError(f'{path}: date-time must include a timezone')
    if isinstance(value, int) and not isinstance(value, bool):
        if 'minimum' in schema and value < schema['minimum']:
            raise ValueError(f'{path}: value is below minimum {schema["minimum"]}')


def validate_record(value: Any, schema: dict | None = None) -> dict:
    """Validate one record against the checked-in JSON Schema and lifecycle gates."""
    selected_schema = schema or json.loads(SCHEMA_PATH.read_text())
    if not isinstance(selected_schema, dict):
        raise ValueError('proposal schema must be a JSON object')
    _validate(value, selected_schema, selected_schema, '$')
    validation = value['lifecycle']['validation']
    stage = value['lifecycle']['stage']
    hardware = validation['hardware']['status']
    if stage == 'hardware-screened' and hardware != 'passed':
        raise ValueError('hardware-screened stage requires a passed hardware gate')
    if hardware == 'passed' and stage != 'hardware-screened':
        raise ValueError('passed hardware gate requires hardware-screened stage')
    return value


def load_record(path: Path) -> dict:
    return validate_record(json.loads(path.read_text()))
