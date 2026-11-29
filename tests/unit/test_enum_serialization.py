"""Unit tests for enum serialization and deserialization."""

from enum import Enum, IntEnum, IntFlag, auto
from typing import Annotated

import pytest
from pydantic import BaseModel, ConfigDict, Field

from kajson import kajson
from kajson.exceptions import KajsonDecoderError
from kajson.json_decoder import UniversalJSONDecoder


class SimpleEnum(Enum):
    """Simple string enum for testing."""

    OPTION_A = "option_a"
    OPTION_B = "option_b"
    OPTION_C = "option_c"


class IntegerEnum(IntEnum):
    """Integer enum for testing."""

    FIRST = 1
    SECOND = 2
    THIRD = 3


class StringEnum(str, Enum):
    """String-valued enum, the shape StrEnum has from Python 3.11, for testing."""

    ALPHA = "alpha"
    BETA = "beta"


class IntegerFlag(IntFlag):
    """Integer flag for testing."""

    READ = 1
    WRITE = 2


class ModelWithValueEnums(BaseModel):
    """A model whose fields are typed with enums that encode as plain values."""

    level: IntegerEnum
    tag: StringEnum
    flags: IntegerFlag


class StrictModelWithIntEnum(BaseModel):
    """A strict model, which refuses the bare value of an IntEnum field."""

    model_config = ConfigDict(strict=True)

    level: IntegerEnum


class StrictModelWithLaxIntEnumField(BaseModel):
    """A strict model whose IntEnum field and list items opt out of strictness, so the bare values validate into members."""

    model_config = ConfigDict(strict=True)

    level: IntegerEnum = Field(strict=False)
    levels: list[Annotated[IntegerEnum, Field(strict=False)]]


class AutoEnum(Enum):
    """Auto-generated enum for testing."""

    RED = auto()
    GREEN = auto()
    BLUE = auto()


# Define complex enum values as constants to avoid mutable class attribute warning
CONFIG_A_VALUE = {"host": "localhost", "port": 8080}
CONFIG_B_VALUE = {"host": "example.com", "port": 443}


class ComplexEnum(Enum):
    """Enum with complex values."""

    CONFIG_A = CONFIG_A_VALUE
    CONFIG_B = CONFIG_B_VALUE


class TestEnumSerialization:
    """Test enum serialization functionality."""

    def test_simple_enum_serialization(self):
        """Test serialization of simple string enum."""
        enum_value = SimpleEnum.OPTION_A

        # Serialize
        json_str = kajson.dumps(enum_value)

        # Check that it contains the expected structure
        assert '"_value_": "option_a"' in json_str
        assert '"_name_": "OPTION_A"' in json_str
        assert '"__class__": "SimpleEnum"' in json_str
        assert '"__module__": "tests.unit.test_enum_serialization"' in json_str

    @pytest.mark.parametrize(
        "member, expected_json, expected_value",
        [
            (IntegerEnum.SECOND, "2", 2),
            (StringEnum.ALPHA, '"alpha"', "alpha"),
            (IntegerFlag.READ | IntegerFlag.WRITE, "3", 3),
        ],
    )
    def test_int_and_str_enum_members_encode_as_plain_values(self, member: Enum, expected_json: str, expected_value: object):
        """An IntEnum, IntFlag or str-valued enum member is written as its plain value, with no class marker, so it decodes as that value."""
        json_str = kajson.dumps(member)
        assert json_str == expected_json

        decoded = kajson.loads(json_str)
        assert decoded == expected_value
        assert type(decoded) is type(expected_value)

    def test_int_and_str_enum_fields_of_a_pydantic_model_round_trip_as_members(self):
        """A field typed with the enum gets its member back: pydantic validates the plain value into it."""
        original = ModelWithValueEnums(level=IntegerEnum.THIRD, tag=StringEnum.BETA, flags=IntegerFlag.WRITE)

        json_str = kajson.dumps(original)
        assert '"level": 3' in json_str
        restored = kajson.loads(json_str)

        assert restored == original
        assert type(restored.level) is IntegerEnum
        assert type(restored.tag) is StringEnum
        assert type(restored.flags) is IntegerFlag

    def test_strict_model_refuses_the_bare_value_of_an_int_enum_field(self):
        """A strict model rejects the plain int kajson writes for an IntEnum member."""
        json_str = kajson.dumps(StrictModelWithIntEnum(level=IntegerEnum.SECOND))

        with pytest.raises(KajsonDecoderError, match="Input should be an instance of IntegerEnum"):
            kajson.loads(json_str)

    def test_strict_model_round_trips_an_int_enum_field_declared_lax(self):
        """Field(strict=False) on the enum, as a field or as a list's items, lets a strict model get its members back."""
        original = StrictModelWithLaxIntEnumField(level=IntegerEnum.SECOND, levels=[IntegerEnum.FIRST, IntegerEnum.THIRD])

        restored = kajson.loads(kajson.dumps(original))

        assert restored == original
        assert type(restored.level) is IntegerEnum
        assert [type(level) for level in restored.levels] == [IntegerEnum, IntegerEnum]

    def test_auto_enum_serialization(self):
        """Test serialization of auto-generated enum."""
        enum_value = AutoEnum.GREEN

        # Serialize
        json_str = kajson.dumps(enum_value)

        # Check that it contains the expected structure
        assert '"_name_": "GREEN"' in json_str
        assert '"__class__": "AutoEnum"' in json_str

    def test_complex_enum_serialization(self):
        """Test serialization of enum with complex values."""
        enum_value = ComplexEnum.CONFIG_A

        # Serialize
        json_str = kajson.dumps(enum_value)

        # Check that it contains the expected structure
        assert '"_name_": "CONFIG_A"' in json_str
        assert '"__class__": "ComplexEnum"' in json_str


class TestEnumDeserialization:
    """Test enum deserialization functionality."""

    def test_simple_enum_roundtrip(self):
        """Test complete roundtrip for simple enum."""
        original = SimpleEnum.OPTION_B

        # Serialize and deserialize
        json_str = kajson.dumps(original)
        restored = kajson.loads(json_str)

        # Verify
        assert isinstance(restored, SimpleEnum)
        assert restored == original
        assert restored.value == "option_b"
        assert restored.name == "OPTION_B"

    def test_auto_enum_roundtrip(self):
        """Test complete roundtrip for auto-generated enum."""
        original = AutoEnum.BLUE

        # Serialize and deserialize
        json_str = kajson.dumps(original)
        restored = kajson.loads(json_str)

        # Verify
        assert isinstance(restored, AutoEnum)
        assert restored == original
        assert restored.name == "BLUE"

    def test_complex_enum_roundtrip(self):
        """Test complete roundtrip for enum with complex values."""
        original = ComplexEnum.CONFIG_B

        # Serialize and deserialize
        json_str = kajson.dumps(original)
        restored = kajson.loads(json_str)

        # Verify
        assert isinstance(restored, ComplexEnum)
        assert restored == original
        assert restored.value == {"host": "example.com", "port": 443}
        assert restored.name == "CONFIG_B"

    def test_all_enum_values_roundtrip(self):
        """Test that all values of an enum can be serialized and deserialized."""
        for enum_value in SimpleEnum:
            json_str = kajson.dumps(enum_value)
            restored = kajson.loads(json_str)

            assert isinstance(restored, SimpleEnum)
            assert restored == enum_value
            assert restored.value == enum_value.value
            assert restored.name == enum_value.name


class TestEnumInContainers:
    """Test enum serialization when contained in other structures."""

    def test_enum_in_list(self):
        """Test enum serialization in a list."""
        original_list = [SimpleEnum.OPTION_A, SimpleEnum.OPTION_C, SimpleEnum.OPTION_B]

        # Serialize and deserialize
        json_str = kajson.dumps(original_list)
        restored_list = kajson.loads(json_str)

        # Verify
        assert len(restored_list) == 3
        for original, restored in zip(original_list, restored_list):
            assert isinstance(restored, SimpleEnum)
            assert restored == original

    def test_enum_in_dict(self):
        """Test enum serialization in a dictionary."""
        original_dict = {"primary": SimpleEnum.OPTION_A, "secondary": SimpleEnum.OPTION_B}

        # Serialize and deserialize
        json_str = kajson.dumps(original_dict)
        restored_dict = kajson.loads(json_str)

        # Verify
        assert "primary" in restored_dict
        assert "secondary" in restored_dict
        assert isinstance(restored_dict["primary"], SimpleEnum)
        assert isinstance(restored_dict["secondary"], SimpleEnum)
        assert restored_dict["primary"] == SimpleEnum.OPTION_A
        assert restored_dict["secondary"] == SimpleEnum.OPTION_B

    def test_mixed_enum_types_in_list(self):
        """Test serialization of list containing different enum types."""
        # Exclude IntEnum for now due to special serialization behavior
        original_list = [SimpleEnum.OPTION_A, AutoEnum.RED]

        # Serialize and deserialize
        json_str = kajson.dumps(original_list)
        restored_list = kajson.loads(json_str)

        # Verify
        assert len(restored_list) == 2
        assert isinstance(restored_list[0], SimpleEnum)
        assert isinstance(restored_list[1], AutoEnum)
        assert restored_list[0] == SimpleEnum.OPTION_A
        assert restored_list[1] == AutoEnum.RED


class TestEnumErrorHandling:
    """Test error handling for enum serialization/deserialization."""

    def test_invalid_enum_reconstruction(self):
        """Test handling of invalid enum data during deserialization."""
        # Create malformed enum data (missing both _name_ and _value_)
        invalid_enum_data = {
            "__class__": "SimpleEnum",
            "__module__": "tests.unit.test_enum_serialization",
            # Missing _name_ and _value_
        }

        decoder = UniversalJSONDecoder()

        # This should handle the error gracefully
        with pytest.raises(Exception):  # Could be KajsonDecoderError or similar
            decoder.universal_decoder(invalid_enum_data)

    def test_enum_with_invalid_name(self):
        """Test handling of enum with invalid name."""
        # Create enum data with invalid name
        invalid_enum_data = {
            "__class__": "SimpleEnum",
            "__module__": "tests.unit.test_enum_serialization",
            "_name_": "INVALID_NAME",
            "_value_": "invalid_value",
        }

        decoder = UniversalJSONDecoder()

        # This should handle the error gracefully
        with pytest.raises(Exception):  # Could be KajsonDecoderError or KeyError
            decoder.universal_decoder(invalid_enum_data)
