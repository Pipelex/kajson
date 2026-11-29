# SPDX-FileCopyrightText: © 2025-2026 Evotis S.A.S.
# SPDX-License-Identifier: Apache-2.0

import datetime

import pytest

from kajson import kajson


class TestDateEncoderDecoder:
    """Test cases for date encoding and decoding functions."""

    def test_json_encode_date(self) -> None:
        """Test json_encode_date function."""
        test_date = datetime.date(2023, 12, 25)
        result = kajson.json_encode_date(test_date)

        expected = {"date": "2023-12-25"}
        assert result == expected

    @pytest.mark.parametrize(
        "date_str, expected",
        [
            ("2023-12-25", datetime.date(2023, 12, 25)),
            ("2024-02-29", datetime.date(2024, 2, 29)),
        ],
    )
    def test_json_decode_date(self, date_str: str, expected: datetime.date) -> None:
        """json_decode_date parses the ISO date, leap day included."""
        result = kajson.json_decode_date({"date": date_str})

        assert result == expected
