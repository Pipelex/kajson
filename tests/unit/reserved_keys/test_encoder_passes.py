# SPDX-FileCopyrightText: © 2025-2026 Evotis S.A.S.
# SPDX-License-Identifier: Apache-2.0

import datetime
import io
import json
from typing import Any

import pytest
from pytest_mock import MockerFixture

import kajson
from kajson.json_encoder import UniversalJSONEncoder
from tests.unit.reserved_keys.reserved_keys_classes import HolderModel, HookObject


class TestEncoderPasses:
    @pytest.mark.parametrize(
        ("topic", "value"),
        [
            ("no reserved key", {"name": "x", "when": datetime.date(2026, 1, 2), "model": HolderModel(data={"a": 1})}),
            ("reserved key in a plain dict", {"__class__": "date", "when": datetime.date(2026, 1, 2)}),
            ("reserved key in a model field", HolderModel(data={"__module__": "datetime"})),
            ("reserved key returned by a hook", HookObject({"__class__": "date"})),
            ("string value equal to a reserved key", {"name": "__class__", "other": ["__module__", "__kajson_escaped__"]}),
            ("reserved key name inside a longer string", {"text": 'a "__class__": "date" b', "__class__x": 1}),
        ],
    )
    def test_dump_and_dumps_agree(self, topic: str, value: Any) -> None:
        """json.dump's chunked path always escapes; dumps writes the same JSON whichever pass it keeps."""
        stream = io.StringIO()
        kajson.dump(value, stream)
        assert kajson.dumps(value) == stream.getvalue(), topic

    @pytest.mark.parametrize(
        "options",
        [
            {"indent": 2},
            {"sort_keys": True},
            {"separators": (",", ":")},
            {"ensure_ascii": False},
        ],
    )
    def test_formatting_options_keep_reserved_keys(self, options: dict[str, Any]) -> None:
        """The usual json.dumps options change the layout, not the round trip."""
        value = {"é": {"__class__": "date", "__module__": "datetime"}, "when": datetime.date(2026, 1, 2), "plain": {"a": 1}}
        assert kajson.loads(kajson.dumps(value, **options)) == value

    def test_clean_data_is_encoded_once(self, mocker: MockerFixture) -> None:
        """When no data holds a reserved key, the first pass is final and nothing is walked."""
        walk = mocker.spy(UniversalJSONEncoder, "iterencode")
        json_string = kajson.dumps({"name": "x", "model": HolderModel(data={"a": 1})})
        assert walk.call_count == 1
        assert json.loads(json_string)["model"]["__class__"] == "HolderModel"

    @pytest.mark.parametrize(
        "value",
        [
            {"data": {"__class__": "date"}},
            {"name": "__module__"},
            HookObject({"__kajson_escaped__": 1}),
        ],
    )
    def test_reserved_key_triggers_escaping_pass(self, mocker: MockerFixture, value: Any) -> None:
        """Data that holds a reserved key, or a string equal to one, is encoded a second time with escaping."""
        walk = mocker.spy(UniversalJSONEncoder, "iterencode")
        kajson.dumps(value)
        assert walk.call_count == 2

    @pytest.mark.parametrize(
        "returned",
        [
            {"__kajson_escaped__": "payload"},
            {"__class__": "Foo", "a": 1, "nested": {"__module__": "m"}},
            {"plain": [{"__class__": "date", "__module__": "datetime"}]},
        ],
    )
    def test_default_callback_results_round_trip(self, returned: dict[str, Any]) -> None:
        """A `default=` callback replaces kajson's own, and the dicts it returns are escaped as data."""

        class Unknown:
            pass

        def callback(_obj: Any) -> dict[str, Any]:
            return returned

        json_string = kajson.dumps(Unknown(), default=callback)
        assert kajson.loads(json_string) == returned

        stream = io.StringIO()
        kajson.dump(Unknown(), stream, default=callback)
        assert kajson.loads(stream.getvalue()) == returned

    @pytest.mark.parametrize("leaf", [{"name": "x"}, {"__class__": 1}], ids=["clean leaf", "reserved leaf"])
    def test_deep_nesting_round_trips(self, leaf: dict[str, Any]) -> None:
        """The escape walk reaches about the depth the JSON encoder itself reaches."""
        value: Any = [leaf]
        for _ in range(900):
            value = [value]
        stream = io.StringIO()
        kajson.dump(value, stream)
        assert kajson.loads(stream.getvalue()) == value
        assert kajson.loads(kajson.dumps(value)) == value
