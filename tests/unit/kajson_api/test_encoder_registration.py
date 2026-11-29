# SPDX-FileCopyrightText: © 2025-2026 Evotis S.A.S.
# SPDX-License-Identifier: Apache-2.0

import datetime
from typing import Any, Callable

import pytest

from kajson import kajson
from kajson.json_decoder import UniversalJSONDecoder
from kajson.json_encoder import UniversalJSONEncoder


class TestEncoderRegistration:
    """kajson registers its default codecs for the datetime types on import."""

    @pytest.mark.parametrize(
        "the_type, encoder_func",
        [
            (datetime.date, kajson.json_encode_date),
            (datetime.datetime, kajson.json_encode_datetime),
            (datetime.time, kajson.json_encode_time),
            (datetime.timedelta, kajson.json_encode_timedelta),
        ],
    )
    def test_default_encoder_registered(self, the_type: type[Any], encoder_func: Callable[[Any], dict[str, Any]]) -> None:
        """Each datetime type has kajson's own encoder registered with UniversalJSONEncoder."""
        assert UniversalJSONEncoder.is_encoder_registered(the_type)
        assert UniversalJSONEncoder.get_registered_encoder(the_type) is encoder_func

    @pytest.mark.parametrize(
        "the_type, decoder_func",
        [
            (datetime.date, kajson.json_decode_date),
            (datetime.datetime, kajson.json_decode_datetime),
            (datetime.time, kajson.json_decode_time),
        ],
    )
    def test_default_decoder_registered(self, the_type: type[Any], decoder_func: Callable[[dict[str, Any]], Any]) -> None:
        """Each datetime type has kajson's own decoder registered with UniversalJSONDecoder."""
        assert UniversalJSONDecoder.is_decoder_registered(the_type)
        assert UniversalJSONDecoder.get_registered_decoder(the_type) is decoder_func
