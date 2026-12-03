# SPDX-FileCopyrightText: © 2025-2026 Evotis S.A.S.
# SPDX-License-Identifier: Apache-2.0

from typing import Any, ClassVar


class ReservedKeyCases:
    """Data values that use kajson's reserved keys, each with a topic."""

    VALUES: ClassVar[list[tuple[str, Any]]] = [
        ("class key alone", {"__class__": "date", "name": "x"}),
        ("module key alone", {"__module__": "datetime", "name": "x"}),
        ("both keys naming a real class", {"__class__": "date", "__module__": "datetime", "year": 2026, "month": 1, "day": 2}),
        ("escape key holding pairs", {"__kajson_escaped__": [["__class__", "date"], ["__module__", "datetime"]]}),
        ("escape key holding text", {"__kajson_escaped__": "text", "name": "x"}),
        ("every reserved key", {"__class__": 1, "__module__": None, "__kajson_escaped__": {"__class__": "date"}}),
        ("reserved key inside a reserved value", {"__class__": {"__module__": {"__class__": "date", "__module__": "datetime"}}}),
        ("list of pairs", [["__class__", "date"], ["__module__", "datetime"]]),
        ("dict without reserved keys", {"name": "x", "nested": {"count": 2}}),
        ("empty dict", {}),
    ]

    PLACEMENTS: ClassVar[list[str]] = [
        "top level",
        "nested in a dict",
        "nested in a list",
        "deep in dicts and lists",
    ]


class EarlierOutput:
    """JSON as kajson 0.9.1 wrote it, before reserved keys were escaped."""

    HOLDER_JSON: ClassVar[str] = (
        '{"holder": {"data": {"name": "x", "nested": {"count": 2}}, "when": {"date": "2026-01-02", "__class__": "date", '
        '"__module__": "datetime"}, "__class__": "DatedHolderModel", "__module__": "tests.unit.reserved_keys.reserved_keys_classes"}, '
        '"at": {"datetime": "2026-01-02 03:04:05.000000", "tzinfo": "UTC", "utcoffset": 0, "__class__": "datetime", "__module__": "datetime"}, '
        '"plain": [{"a": 1}]}'
    )


class MalformedEscapeEntries:
    """JSON objects whose escape entry the decoder refuses, with the message it gives."""

    CASES: ClassVar[list[tuple[str, str, str]]] = [
        ("entry is an object", '{"__kajson_escaped__": {"name": "x"}}', "must be a list of"),
        ("entry is text", '{"__kajson_escaped__": "__class__"}', "must be a list of"),
        ("item is not a pair", '{"__kajson_escaped__": ["__class__"]}', "must be a [key, value] pair"),
        ("pair has three items", '{"__kajson_escaped__": [["__class__", "date", "extra"]]}', "must be a [key, value] pair"),
        ("pair has one item", '{"__kajson_escaped__": [["__class__"]]}', "must be a [key, value] pair"),
        ("key outside the reserved set", '{"__kajson_escaped__": [["name", "x"]]}', "may only hold the keys"),
        ("key is not a string", '{"__kajson_escaped__": [[1, "x"]]}', "may only hold the keys"),
        ("key given twice", '{"__kajson_escaped__": [["__class__", "a"], ["__class__", "b"]]}', "more than once"),
        ("key also outside the entry", '{"__module__": "x", "__kajson_escaped__": [["__module__", "y"]]}', "also holds outside it"),
        (
            "malformed entry inside a marker object",
            '{"__class__": "date", "__module__": "datetime", "date": "2026-01-02", "__kajson_escaped__": 3}',
            "must be a list of",
        ),
    ]
