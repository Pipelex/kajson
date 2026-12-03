# SPDX-FileCopyrightText: © 2025-2026 Evotis S.A.S.
# SPDX-License-Identifier: Apache-2.0

import pytest

import kajson
from kajson.exceptions import KajsonDecoderError
from tests.unit.reserved_keys.reserved_keys_classes import PACKAGE_NAME
from tests.unit.reserved_keys.test_data import MalformedEscapeEntries


class TestEscapeEntryRefusals:
    @pytest.mark.parametrize("safe", [False, True], ids=["permissive", "safe"])
    @pytest.mark.parametrize(("topic", "json_string", "message"), MalformedEscapeEntries.CASES)
    def test_malformed_escape_entry_is_refused(self, safe: bool, topic: str, json_string: str, message: str) -> None:
        """A malformed escape entry raises KajsonDecoderError in both modes, at the top level and nested."""
        for wrapped in (json_string, f'{{"outer": [{json_string}]}}'):
            with pytest.raises(KajsonDecoderError, match="Malformed escape entry") as excinfo:
                if safe:
                    kajson.loads(wrapped, safe=True, importable_packages=[PACKAGE_NAME])
                else:
                    kajson.loads(wrapped)
            assert message in str(excinfo.value), topic

    def test_refusal_message_leaves_out_values(self) -> None:
        """The message names the shape that is wrong, never the payload's values."""
        with pytest.raises(KajsonDecoderError) as excinfo:
            kajson.loads('{"__kajson_escaped__": [["secret-key-name", "secret-value"]]}', safe=True)
        assert "secret" not in str(excinfo.value)
