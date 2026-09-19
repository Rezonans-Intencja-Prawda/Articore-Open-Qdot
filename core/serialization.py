"""Typed canonical encoding; no user equality, string, iteration or copy hooks.

Supported: exact None/bool/int/finite float/str/list/tuple/dict with string keys,
and exact datetime.date. Subclasses, custom objects and cycles are rejected.
This data contract is not a security boundary against code in the same process.
"""
from __future__ import annotations

import datetime
import hashlib
import json
import math

VALUE_SCHEMA_VERSION = "articore-value/1"
MAX_VALUE_DEPTH = 64


def _encode(value, active: set[int], depth: int):
    if depth > MAX_VALUE_DEPTH:
        raise ValueError("value nesting exceeds the supported depth of 64")
    kind = type(value)
    if value is None:
        return ["none"]
    if kind is bool:
        return ["bool", value]
    if kind is int:
        return ["int", hex(value)]
    if kind is float:
        if not math.isfinite(value):
            raise ValueError("numeric values must be finite")
        return ["float", value.hex()]
    if kind is str:
        return ["str", value]
    if kind is datetime.date:
        return ["date", datetime.date.isoformat(value)]
    if kind is not list and kind is not tuple and kind is not dict:
        raise TypeError("unsupported value type; only exact documented types are accepted")
    identity = id(value)
    if identity in active:
        raise ValueError("cyclic values are not supported")
    active.add(identity)
    try:
        if kind is dict:
            if any(type(key) is not str for key in value):
                raise TypeError("dictionary keys must be exact strings")
            return ["dict", [[key, _encode(value[key], active, depth + 1)] for key in sorted(value)]]
        return ["list" if kind is list else "tuple", [_encode(item, active, depth + 1) for item in value]]
    finally:
        active.remove(identity)


def _decode(encoded):
    # Input exclusively produced by _encode, never accepted from a caller.
    tag = encoded[0]
    if tag == "none":
        return None
    value = encoded[1]
    if tag in ("bool", "str"):
        return value
    if tag == "int":
        return int(value, 16)
    if tag == "float":
        return float.fromhex(value)
    if tag == "date":
        return datetime.date.fromisoformat(value)
    if tag == "dict":
        return {key: _decode(item) for key, item in value}
    items = [_decode(item) for item in value]
    return items if tag == "list" else tuple(items)


def snapshot(value):
    """Validate and detach mutable containers in one traversal of the input."""
    return _decode(_encode(value, set(), 0))


def canonical_bytes(value) -> bytes:
    """Encode types explicitly; floats preserve signed zero and binary value."""
    document = [VALUE_SCHEMA_VERSION, _encode(value, set(), 0)]
    return json.dumps(document, ensure_ascii=True, allow_nan=False, separators=(",", ":")).encode("ascii")


def content_digest(value) -> str:
    return hashlib.sha256(canonical_bytes(value)).hexdigest()


def typed_equal(expected, observed) -> bool:
    """Equality of typed values, not evidence that an expectation is true."""
    return canonical_bytes(expected) == canonical_bytes(observed)
