# SPDX-FileCopyrightText: © 2025-2026 Evotis S.A.S.
# SPDX-License-Identifier: Apache-2.0

import importlib
from pathlib import Path

import pytest
from pytest_mock import MockerFixture

from kajson.json_decoder import UniversalJSONDecoder
from kajson.json_encoder import UniversalJSONEncoder

EXAMPLES_DIR = Path(__file__).resolve().parents[2] / "examples"
EXAMPLE_MODULE_NAMES = sorted(path.stem for path in EXAMPLES_DIR.glob("ex_*.py"))


class TestExamples:
    def test_examples_are_found(self):
        """The glob finds the examples, so a moved or emptied examples directory cannot pass silently."""
        assert EXAMPLE_MODULE_NAMES, f"no example found in {EXAMPLES_DIR}"

    @pytest.mark.parametrize("module_name", EXAMPLE_MODULE_NAMES)
    def test_example_main_runs(self, mocker: MockerFixture, module_name: str):
        """Each example's main() runs its own assertions, so a broken README example fails the suite.

        Some examples register codecs on the class-level registries; restoring them after each run
        keeps those registrations from reaching the tests that run later.
        """
        mocker.patch.dict(UniversalJSONEncoder._encoders)  # pyright: ignore[reportPrivateUsage]
        mocker.patch.dict(UniversalJSONDecoder._decoders)  # pyright: ignore[reportPrivateUsage]
        example_module = importlib.import_module(f"examples.{module_name}")
        example_module.main()
