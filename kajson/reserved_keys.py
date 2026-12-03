# SPDX-FileCopyrightText: © 2025-2026 Evotis S.A.S.
# SPDX-License-Identifier: Apache-2.0

"""The keys kajson reserves in a JSON object, and how data that uses them round-trips.

kajson marks an object it encodes with `__class__` and `__module__`, and its decoder
reads any JSON object holding `__class__` as such a marker. A dict that is data, a
plain dict at any depth or the dict an encoding hook returns, may hold those keys too.
So the encoder moves every reserved key of such a dict into one escape entry, a list
of `[key, value]` pairs under `__kajson_escaped__`, and the decoder takes that entry
out before reading the marker and puts the keys back afterwards:

    {"name": "x", "__class__": "Foo"}
    is written as
    {"name": "x", "__kajson_escaped__": [["__class__", "Foo"]]}

The entry is a list rather than a nested object because JSON objects are decoded from
the innermost outwards: a nested object holding `__class__` would be read as a marker
before its parent was seen, whereas a list is never handed to the object hook.
"""

from __future__ import annotations

from typing import Any, cast

from kajson.exceptions import KajsonDecoderError

CLASS_KEY = "__class__"
MODULE_KEY = "__module__"
ESCAPE_KEY = "__kajson_escaped__"

# The order in which the escape entry lists the keys it holds.
RESERVED_KEYS: tuple[str, ...] = (CLASS_KEY, MODULE_KEY, ESCAPE_KEY)

_CONTAINER_TYPES = (dict, list, tuple)


#########################################################################################
# Encoding side
#########################################################################################


def escape_reserved_keys(value: Any, *, check_circular: bool) -> Any:
    """Return `value` with the reserved keys of every dict inside it moved into an escape entry.

    Walks dicts, lists and tuples only; any other object is left for the encoder, which
    escapes the dict it builds for that object in turn. Nothing is copied unless it has
    to change: a container with nothing to escape anywhere inside it comes back as the
    very same object, and a changed tuple comes back as a list, which JSON writes alike.

    Args:
        value: The value about to be written as JSON.
        check_circular: Track the containers being walked, so that a reference cycle is
            handed back untouched for the JSON encoder to report, instead of recursing
            forever. Mirrors `json.JSONEncoder.check_circular`.

    Returns:
        The value to write in place of `value`.
    """
    active: set[int] | None = set() if check_circular else None
    if isinstance(value, _CONTAINER_TYPES):
        return _escape_container(value, active)
    return value


def _escape_container(container: Any, active: set[int] | None) -> Any:
    """Escape a dict, list or tuple; `container` is known to be one of them."""
    if active is not None:
        container_id = id(container)
        if container_id in active:
            # A cycle: leave it as is, so the JSON encoder raises its own circular-reference error.
            return container
        active.add(container_id)
        try:
            return _escape_known_container(container, active)
        finally:
            active.discard(container_id)
    return _escape_known_container(container, active)


def _escape_known_container(container: Any, active: set[int] | None) -> Any:
    if isinstance(container, dict):
        return _escape_dict(cast(dict[Any, Any], container), active)
    return _escape_sequence(cast("list[Any] | tuple[Any, ...]", container), active)


def _escape_dict(the_dict: dict[Any, Any], active: set[int] | None) -> dict[Any, Any]:
    result: dict[Any, Any] | None = None
    for key, item in the_dict.items():
        if isinstance(item, _CONTAINER_TYPES):
            escaped_item = _escape_container(item, active)
            if escaped_item is not item:
                if result is None:
                    result = dict(the_dict)
                result[key] = escaped_item
    if CLASS_KEY in the_dict or MODULE_KEY in the_dict or ESCAPE_KEY in the_dict:
        if result is None:
            result = dict(the_dict)
        escaped_pairs: list[list[Any]] = []
        for reserved_key in RESERVED_KEYS:
            if reserved_key in result:
                escaped_pairs.append([reserved_key, result.pop(reserved_key)])
        result[ESCAPE_KEY] = escaped_pairs
    if result is None:
        return the_dict
    return result


def _escape_sequence(sequence: list[Any] | tuple[Any, ...], active: set[int] | None) -> list[Any] | tuple[Any, ...]:
    result: list[Any] | None = None
    for index, item in enumerate(sequence):
        if isinstance(item, _CONTAINER_TYPES):
            escaped_item = _escape_container(item, active)
            if escaped_item is not item:
                if result is None:
                    result = list(sequence)
                result[index] = escaped_item
    if result is None:
        return sequence
    return result


#########################################################################################
# Decoding side
#########################################################################################


def pop_escaped_keys(the_dict: dict[str, Any]) -> dict[str, Any] | None:
    """Take the escape entry out of a decoded JSON object and return the keys it holds.

    Args:
        the_dict: A JSON object as the decoder received it; its escape entry is removed.

    Returns:
        The escaped keys and their values, or None when the object has no escape entry.

    Raises:
        KajsonDecoderError: When the entry is not a list of `[key, value]` pairs whose
            keys are distinct reserved keys. The message leaves out the payload's values.
    """
    if ESCAPE_KEY not in the_dict:
        return None
    entry = the_dict.pop(ESCAPE_KEY)
    if not isinstance(entry, list):
        msg = f"Malformed escape entry: '{ESCAPE_KEY}' must be a list of [key, value] pairs"
        raise KajsonDecoderError(msg)
    escaped_keys: dict[str, Any] = {}
    for pair in cast(list[Any], entry):
        if not isinstance(pair, list) or len(cast(list[Any], pair)) != 2:
            msg = f"Malformed escape entry: every item of '{ESCAPE_KEY}' must be a [key, value] pair"
            raise KajsonDecoderError(msg)
        key, value = cast(list[Any], pair)
        if not isinstance(key, str) or key not in RESERVED_KEYS:
            msg = f"Malformed escape entry: '{ESCAPE_KEY}' may only hold the keys {', '.join(repr(name) for name in RESERVED_KEYS)}"
            raise KajsonDecoderError(msg)
        if key in escaped_keys:
            msg = f"Malformed escape entry: '{ESCAPE_KEY}' holds the key {key!r} more than once"
            raise KajsonDecoderError(msg)
        escaped_keys[key] = value
    return escaped_keys


def restore_escaped_keys(the_dict: dict[str, Any], escaped_keys: dict[str, Any]) -> None:
    """Put the keys an escape entry held back into the object they were taken from.

    Raises:
        KajsonDecoderError: When the object already holds one of those keys outside the entry.
    """
    for key, value in escaped_keys.items():
        if key in the_dict:
            msg = f"Malformed escape entry: '{ESCAPE_KEY}' holds the key {key!r}, which the object also holds outside it"
            raise KajsonDecoderError(msg)
        the_dict[key] = value
