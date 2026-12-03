# SPDX-FileCopyrightText: © 2025-2026 Evotis S.A.S.
# SPDX-License-Identifier: Apache-2.0

import json
from typing import Any

import pytest

import kajson
from kajson.reserved_keys import ESCAPE_KEY, escape_reserved_keys


class TestEscapeReservedKeys:
    @pytest.mark.parametrize("check_circular", [True, False])
    def test_untouched_containers_are_not_copied(self, check_circular: bool) -> None:
        """A container with nothing to escape comes back as the very same object, at every level."""
        inner = {"name": "x", "items": [1, 2, {"count": 3}]}
        value = {"inner": inner, "listed": [inner, (inner,)]}
        assert escape_reserved_keys(value, check_circular=check_circular) is value
        assert escape_reserved_keys([value], check_circular=check_circular)[0] is value

    @pytest.mark.parametrize("check_circular", [True, False])
    def test_only_the_path_to_a_reserved_key_is_copied(self, check_circular: bool) -> None:
        """Siblings of a dict holding a reserved key are shared, and the input is left unchanged."""
        sibling = {"name": "x"}
        value: dict[str, Any] = {"sibling": sibling, "path": [{"__class__": "date", "name": "y"}]}
        result = escape_reserved_keys(value, check_circular=check_circular)

        assert result is not value
        assert result["sibling"] is sibling
        assert result["path"] == [{"name": "y", ESCAPE_KEY: [["__class__", "date"]]}]
        assert value == {"sibling": sibling, "path": [{"__class__": "date", "name": "y"}]}

    def test_escape_entry_lists_keys_in_reserved_order(self) -> None:
        """The escape entry lists the keys in a fixed order, whatever the dict's order."""
        value = {ESCAPE_KEY: 3, "__module__": "m", "name": "x", "__class__": "c"}
        assert escape_reserved_keys(value, check_circular=True) == {
            "name": "x",
            ESCAPE_KEY: [["__class__", "c"], ["__module__", "m"], [ESCAPE_KEY, 3]],
        }

    def test_scalars_and_objects_are_left_alone(self) -> None:
        """Anything other than a dict, list or tuple is handed back as is, for the encoder to handle."""
        marker = object()
        for value in ("__class__", 3, None, marker):
            assert escape_reserved_keys(value, check_circular=True) is value

    @pytest.mark.parametrize("with_reserved_key", [False, True])
    def test_reference_cycle_still_reports_circular_reference(self, with_reserved_key: bool) -> None:
        """A cycle is left for the JSON encoder, which reports it as it always has."""
        cyclic: dict[str, Any] = {"name": "x"}
        if with_reserved_key:
            cyclic["__class__"] = "date"
        cyclic["self"] = [cyclic]
        with pytest.raises(ValueError, match="Circular reference detected"):
            kajson.dumps(cyclic)

    def test_shared_dict_is_escaped_at_each_place(self) -> None:
        """A dict reached twice without a cycle is escaped at both places."""
        shared = {"__class__": "date"}
        json_string = kajson.dumps({"first": shared, "second": [shared]})
        assert json.loads(json_string) == {
            "first": {ESCAPE_KEY: [["__class__", "date"]]},
            "second": [{ESCAPE_KEY: [["__class__", "date"]]}],
        }
        assert kajson.loads(json_string) == {"first": shared, "second": [shared]}
