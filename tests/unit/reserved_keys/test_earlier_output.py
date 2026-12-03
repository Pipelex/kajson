# SPDX-FileCopyrightText: © 2025-2026 Evotis S.A.S.
# SPDX-License-Identifier: Apache-2.0

import datetime

import pytest

import kajson
from tests.unit.reserved_keys.reserved_keys_classes import PACKAGE_NAME, DatedHolderModel
from tests.unit.reserved_keys.test_data import EarlierOutput


class TestEarlierOutput:
    @pytest.mark.parametrize("safe", [False, True], ids=["permissive", "safe"])
    def test_earlier_output_decodes_the_same(self, safe: bool) -> None:
        """JSON written before reserved keys were escaped carries no escape entry and decodes as it did."""
        if safe:
            result = kajson.loads(EarlierOutput.HOLDER_JSON, safe=True, importable_packages=[PACKAGE_NAME])
        else:
            result = kajson.loads(EarlierOutput.HOLDER_JSON)

        assert result == {
            "holder": DatedHolderModel(data={"name": "x", "nested": {"count": 2}}, when=datetime.date(2026, 1, 2)),
            "at": datetime.datetime(2026, 1, 2, 3, 4, 5, tzinfo=datetime.timezone.utc),
            "plain": [{"a": 1}],
        }

    def test_output_without_reserved_keys_is_unchanged(self) -> None:
        """Encoding the same objects today writes the same JSON, since none of their data holds a reserved key."""
        value = {
            "holder": DatedHolderModel(data={"name": "x", "nested": {"count": 2}}, when=datetime.date(2026, 1, 2)),
            "at": datetime.datetime(2026, 1, 2, 3, 4, 5, tzinfo=datetime.timezone.utc),
            "plain": [{"a": 1}],
        }
        assert kajson.dumps(value) == EarlierOutput.HOLDER_JSON
