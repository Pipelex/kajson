# SPDX-FileCopyrightText: © 2025-2026 Evotis S.A.S.
# SPDX-License-Identifier: Apache-2.0

import datetime
from zoneinfo import ZoneInfo

import pytest

from kajson import kajson
from kajson.exceptions import KajsonDecoderError


class TestTimeEncoderDecoder:
    """Test cases for time encoding and decoding functions."""

    def test_json_encode_time_naive(self) -> None:
        """Test json_encode_time with naive time (covers line 152)."""
        test_time = datetime.time(14, 30, 45, 123456)
        result = kajson.json_encode_time(test_time)

        expected = {"time": "14:30:45.123456", "tzinfo": None, "utcoffset": None}
        assert result == expected

    def test_json_encode_time_with_timezone(self) -> None:
        """Test json_encode_time with timezone-aware time."""
        timezone = ZoneInfo("America/New_York")
        test_time = datetime.time(14, 30, 45, 123456, tzinfo=timezone)
        result = kajson.json_encode_time(test_time)

        # A named zone on a bare time has no resolvable offset (no date), so only the name is stored
        expected = {"time": "14:30:45.123456", "tzinfo": "America/New_York", "utcoffset": None}
        assert result == expected

    @pytest.mark.parametrize(
        "time_str, expected",
        [
            ("14:30:45.123456", datetime.time(14, 30, 45, 123456)),
            ("14:30:45.000000", datetime.time(14, 30, 45, 0)),
            ("09:15:30.000001", datetime.time(9, 15, 30, 1)),
        ],
    )
    def test_json_decode_time_naive(self, time_str: str, expected: datetime.time) -> None:
        """json_decode_time parses a naive time, whatever its microseconds."""
        result = kajson.json_decode_time({"time": time_str, "tzinfo": None})

        assert result == expected
        assert result.tzinfo is None

    def test_json_decode_time_with_timezone(self) -> None:
        """Test json_decode_time with timezone."""
        timezone = ZoneInfo("UTC")
        test_dict = {"time": "14:30:45.123456", "tzinfo": timezone}
        result = kajson.json_decode_time(test_dict)

        expected = datetime.time(14, 30, 45, 123456, tzinfo=timezone)
        assert result == expected
        assert result.tzinfo is timezone

    def test_json_decode_time_missing_time_field(self) -> None:
        """Test json_decode_time with missing time field."""
        test_dict = {"tzinfo": None}

        with pytest.raises(KajsonDecoderError) as excinfo:
            kajson.json_decode_time(test_dict)

        assert "Could not decode time from json: time field is required" in str(excinfo.value)
