# SPDX-FileCopyrightText: © 2025-2026 Evotis S.A.S.
# SPDX-License-Identifier: Apache-2.0

import datetime
import json
from types import SimpleNamespace
from typing import Any, cast

import pytest

import kajson
from tests.unit.reserved_keys.reserved_keys_classes import PACKAGE_NAME, AttributeBag, DatedHolderModel, HolderModel, HookObject, PlainObject
from tests.unit.reserved_keys.test_data import ReservedKeyCases


def _place(value: Any, placement: str) -> Any:
    """Put a value where the placement says, inside plain containers."""
    match placement:
        case "top level":
            return value
        case "nested in a dict":
            return {"outer": value, "other": 1}
        case "nested in a list":
            return [1, value, "x"]
        case "deep in dicts and lists":
            return {"level1": [{"level2": {"level3": [value, value]}}]}
        case _:
            msg = f"Unknown placement {placement!r}"
            raise ValueError(msg)


def _round_trip(value: Any, *, safe: bool) -> Any:
    json_string = kajson.dumps(value)
    if safe:
        return kajson.loads(json_string, safe=True, importable_packages=[PACKAGE_NAME])
    return kajson.loads(json_string)


MODES = pytest.mark.parametrize("safe", [False, True], ids=["permissive", "safe"])


class TestReservedKeyRoundTrip:
    @MODES
    @pytest.mark.parametrize("placement", ReservedKeyCases.PLACEMENTS)
    @pytest.mark.parametrize(("topic", "value"), ReservedKeyCases.VALUES)
    def test_plain_containers_round_trip(self, safe: bool, placement: str, topic: str, value: Any) -> None:
        """A value holding reserved keys comes back equal, wherever it sits among plain dicts and lists."""
        original = _place(value, placement)
        assert _round_trip(original, safe=safe) == original, topic

    @MODES
    @pytest.mark.parametrize(("topic", "value"), ReservedKeyCases.VALUES)
    def test_model_dict_field_round_trips(self, safe: bool, topic: str, value: Any) -> None:
        """A model's dict[str, Any] and list fields keep reserved keys, as the field's own keys or deeper."""
        data: dict[str, Any] = cast(dict[str, Any], value) if isinstance(value, dict) else {"value": value}
        original = HolderModel(data=data, items=[value, {"inner": value}])
        result = _round_trip(original, safe=safe)
        assert isinstance(result, HolderModel), topic
        assert result == original, topic

    @MODES
    def test_marked_objects_beside_reserved_keys_round_trip(self, safe: bool) -> None:
        """Objects kajson marks still decode as themselves next to data that holds reserved keys."""
        lookalike = {"__class__": "date", "__module__": "datetime", "date": "2026-01-02"}
        original = {
            "holder": DatedHolderModel(data={"lookalike": lookalike}, when=datetime.date(2026, 1, 2)),
            "when": datetime.date(2026, 1, 2),
            "lookalike": lookalike,
        }
        result = _round_trip(original, safe=safe)
        assert result == original
        assert isinstance(result["when"], datetime.date)
        assert result["lookalike"] == lookalike
        assert isinstance(result["holder"].data["lookalike"], dict)

    @MODES
    def test_hook_keys_are_data(self, safe: bool) -> None:
        """A hook's own __class__ and __module__ come back as data, and the marker names the real class."""
        encoded = {"__class__": "date", "__module__": "datetime", "payload": {"__class__": "date", "__module__": "datetime"}}
        json_string = kajson.dumps(HookObject(encoded))
        assert '"__class__": "HookObject"' in json_string

        result = _round_trip(HookObject(encoded), safe=safe)

        assert isinstance(result, HookObject)
        assert result.encoded == encoded

    @MODES
    def test_tuples_round_trip_as_lists(self, safe: bool) -> None:
        """A tuple holding a dict with reserved keys is written as a JSON array, like any tuple."""
        value = {"__class__": "date"}
        assert _round_trip((value, (value,)), safe=safe) == [value, [value]]

    @MODES
    def test_dict_subclasses_round_trip_as_dicts(self, safe: bool) -> None:
        """A dict subclass with reserved keys is written as a JSON object, like any dict subclass."""
        original: dict[str, Any] = {"__class__": "date", "name": "x"}

        class SubDict(dict[str, Any]):
            pass

        assert _round_trip(SubDict(original), safe=safe) == original

    def test_dict_attribute_round_trips(self) -> None:
        """An object encoded through its __dict__ keeps reserved keys in a dict attribute and in its own keys."""
        payload = {"__class__": "date", "__module__": "datetime", "year": 2026}
        result = kajson.loads(kajson.dumps(PlainObject(payload)))
        assert isinstance(result, PlainObject)
        assert result.payload == payload

    @pytest.mark.parametrize(
        "attributes",
        [
            {"name": "x", "__module__": "datetime"},
            {"name": "x", "__module__": 42},
            {"__module__": "datetime", "__class__": "date", "__kajson_escaped__": "x"},
        ],
    )
    def test_instance_data_never_sets_the_marker(self, attributes: dict[str, Any]) -> None:
        """An instance whose __dict__ holds __module__ is marked with its class's module, and its data round-trips."""
        holder = AttributeBag()
        holder.__dict__.update(attributes)
        namespace = SimpleNamespace(**attributes)

        for original in (holder, namespace):
            json_string = kajson.dumps(original)
            marker = json.loads(json_string)
            assert marker["__class__"] == type(original).__name__
            assert marker["__module__"] == type(original).__module__
            result = kajson.loads(json_string)
            assert type(result) is type(original)
            assert vars(result) == vars(original)
