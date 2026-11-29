# SPDX-FileCopyrightText: © 2025-2026 Evotis S.A.S.
# SPDX-License-Identifier: Apache-2.0

from zoneinfo import ZoneInfo

import pytest

from kajson import kajson


class TestTimezoneEncoder:
    """Test cases for timezone encoding functions."""

    @pytest.mark.parametrize("zone_name", ["America/New_York", "UTC"])
    def test_json_encode_timezone(self, zone_name: str) -> None:
        """json_encode_timezone writes the zone's IANA key."""
        result = kajson.json_encode_timezone(ZoneInfo(zone_name))

        assert result == {"zone": zone_name}
