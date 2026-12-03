# SPDX-FileCopyrightText: © 2025-2026 Evotis S.A.S.
# SPDX-License-Identifier: Apache-2.0

"""Classes whose instances carry dicts with reserved keys through a round trip.

They live at module level so that the marker kajson writes for them resolves from sys.modules.
"""

import datetime
from typing import Any

from pydantic import BaseModel, Field
from typing_extensions import Self

MODULE_NAME = __name__
PACKAGE_NAME = MODULE_NAME.rsplit(".", 1)[0]


class HolderModel(BaseModel):
    """A pydantic model with a free-form dict field and a list field."""

    data: dict[str, Any]
    items: list[Any] = Field(default_factory=list)


class DatedHolderModel(BaseModel):
    """A pydantic model mixing a free-form dict with a type kajson marks."""

    data: dict[str, Any]
    when: datetime.date


class HookObject:
    """An object whose encoding hook returns reserved keys among its own."""

    def __init__(self, encoded: dict[str, Any]) -> None:
        self.encoded = encoded

    def __json_encode__(self) -> dict[str, Any]:
        return self.encoded

    @classmethod
    def __json_decode__(cls, the_dict: dict[str, Any]) -> Self:
        return cls(the_dict)


class PlainObject:
    """An object encoded through its `__dict__`, with a free-form dict attribute."""

    def __init__(self, payload: dict[str, Any]) -> None:
        self.payload = payload


class AttributeBag:
    """An object with a no-argument constructor, which kajson rebuilds by replacing its `__dict__`."""
