# SPDX-FileCopyrightText: © 2025-2026 Evotis S.A.S.
# SPDX-License-Identifier: Apache-2.0

import json
import warnings
from typing import Any, Dict, Generator

import pytest
from pytest_mock import MockerFixture
from typing_extensions import override

from kajson.exceptions import UnijsonEncoderError
from kajson.json_encoder import UniversalJSONEncoder, _get_type_module  # pyright: ignore[reportPrivateUsage]


class MockClassWithJsonEncode:
    """Mock class with __json_encode__ method."""

    def __init__(self, data: str):
        self.data = data

    def __json_encode__(self) -> Dict[str, Any]:
        return {"data": self.data}

    @override
    def __eq__(self, other: Any) -> bool:
        return isinstance(other, MockClassWithJsonEncode) and self.data == other.data


class MockClassWithFailingJsonEncode:
    """Mock class with __json_encode__ method that fails."""

    def __init__(self, data: str):
        self.data = data

    def __json_encode__(self) -> Dict[str, Any]:
        raise ValueError("Intentional failure in __json_encode__")


class MockClassWithDict:
    """Mock class that uses __dict__ for encoding."""

    def __init__(self, name: str, value: int):
        self.name = name
        self.value = value

    @override
    def __eq__(self, other: Any) -> bool:
        return isinstance(other, MockClassWithDict) and self.name == other.name and self.value == other.value


class MockClassWithoutDict:
    """Mock class without __dict__ attribute."""

    __slots__ = ["data"]

    def __init__(self, data: str):
        self.data = data


@pytest.fixture(autouse=True)
def setup_encoder() -> Generator[UniversalJSONEncoder, None, None]:
    """Set up test fixtures for each test.

    The encoder registry is a process-global ClassVar and kajson registers its default codecs
    (date/datetime/time/timedelta/ZoneInfo) once at import time. Snapshot it before clearing and
    restore it after, so these tests don't leak an empty registry into later test modules.
    """
    saved_encoders = dict(UniversalJSONEncoder._encoders)  # pyright: ignore[reportPrivateUsage]
    UniversalJSONEncoder.clear_encoders()
    encoder = UniversalJSONEncoder()
    yield encoder
    UniversalJSONEncoder.clear_encoders()
    UniversalJSONEncoder._encoders.update(saved_encoders)  # pyright: ignore[reportPrivateUsage]


class TestUniversalJSONEncoder:
    """Test cases for UniversalJSONEncoder class."""

    def test_register_valid_type_and_function(self) -> None:
        """Test registering a valid type and encoding function."""

        def test_encoder(obj: MockClassWithDict) -> Dict[str, Any]:
            return {"encoded_name": obj.name, "encoded_value": obj.value}

        UniversalJSONEncoder.register(MockClassWithDict, test_encoder)
        assert UniversalJSONEncoder.is_encoder_registered(MockClassWithDict)
        assert UniversalJSONEncoder.get_registered_encoder(MockClassWithDict) is test_encoder

    def test_register_invalid_type_raises_error(self) -> None:
        """Test that registering invalid type raises ValueError (covers line 92)."""

        def test_encoder(data: Dict[str, Any]) -> Dict[str, Any]:
            return data

        with pytest.raises(ValueError) as excinfo:
            UniversalJSONEncoder.register("not_a_type", test_encoder)  # type: ignore[arg-type]

        assert "Expected a type/class" in str(excinfo.value)

    def test_register_invalid_function_raises_error(self) -> None:
        """Test that registering invalid function raises ValueError (covers line 94)."""
        with pytest.raises(ValueError) as excinfo:
            UniversalJSONEncoder.register(MockClassWithDict, "not_a_function")  # type: ignore[arg-type]

        assert "Expected a function" in str(excinfo.value)

    def test_json_dumps_with_builtin_type(self) -> None:
        """Ensure json.dumps works with UniversalJSONEncoder for built-in serialisable types."""
        json_result = json.dumps("test_string", cls=UniversalJSONEncoder)
        assert json_result == '"test_string"'

    def test_default_with_registered_encoder_success(self, setup_encoder: UniversalJSONEncoder) -> None:
        """Test default method with successfully registered encoder."""
        encoder = setup_encoder

        def test_encoder(obj: MockClassWithDict) -> Dict[str, Any]:
            return {"encoded_name": obj.name, "encoded_value": obj.value}

        UniversalJSONEncoder.register(MockClassWithDict, test_encoder)

        test_obj = MockClassWithDict("test", 42)
        result = encoder.default(test_obj)

        expected = {
            "encoded_name": "test",
            "encoded_value": 42,
            "__class__": "MockClassWithDict",
            "__module__": "tests.unit.test_json_encoder",
        }
        assert result == expected

    def test_default_with_registered_encoder_failure_no_fallback(self, setup_encoder: UniversalJSONEncoder) -> None:
        """Test registered encoder failure when fallback disabled (covers lines 130-136)."""
        encoder = setup_encoder

        def failing_encoder(obj: MockClassWithDict) -> Dict[str, Any]:
            raise ValueError("Encoder failed")

        UniversalJSONEncoder.register(MockClassWithDict, failing_encoder)

        test_obj = MockClassWithDict("test", 42)

        with pytest.raises(UnijsonEncoderError) as excinfo:
            encoder.default(test_obj)

        assert "Encoding function failing_encoder used for type" in str(excinfo.value)
        assert "raised an exception" in str(excinfo.value)

    def test_default_with_registered_encoder_failure_with_fallback(self, setup_encoder: UniversalJSONEncoder, mocker: MockerFixture) -> None:
        """Test registered encoder failure when fallback enabled (covers lines 133-134)."""
        encoder = setup_encoder
        mocker.patch("kajson.json_encoder.IS_ENCODER_FALLBACK_ENABLED", True)

        def failing_encoder(obj: MockClassWithDict) -> Dict[str, Any]:
            raise ValueError("Encoder failed")

        UniversalJSONEncoder.register(MockClassWithDict, failing_encoder)

        test_obj = MockClassWithDict("test", 42)

        with warnings.catch_warnings(record=True) as w:
            warnings.simplefilter("always")
            result = encoder.default(test_obj)

            # Should fall back to __dict__ encoding
            assert result["name"] == "test"
            assert result["value"] == 42
            assert result["__class__"] == "MockClassWithDict"
            assert len(w) == 1
            assert "Encoding function failing_encoder used for type" in str(w[0].message)

    def test_default_with_json_encode_method_success(self, setup_encoder: UniversalJSONEncoder) -> None:
        """Test default method with successful __json_encode__ method."""
        encoder = setup_encoder
        test_obj = MockClassWithJsonEncode("test_data")
        result = encoder.default(test_obj)

        expected = {
            "data": "test_data",
            "__class__": "MockClassWithJsonEncode",
            "__module__": "tests.unit.test_json_encoder",
        }
        assert result == expected

    def test_default_with_json_encode_method_failure_no_fallback(self, setup_encoder: UniversalJSONEncoder) -> None:
        """Test __json_encode__ method failure when fallback disabled (covers lines 145-150)."""
        encoder = setup_encoder
        test_obj = MockClassWithFailingJsonEncode("test_data")

        with pytest.raises(UnijsonEncoderError) as excinfo:
            encoder.default(test_obj)

        assert "Method __json_encode__() used for type" in str(excinfo.value)
        assert "raised an exception" in str(excinfo.value)

    def test_default_with_json_encode_method_failure_with_fallback(self, setup_encoder: UniversalJSONEncoder, mocker: MockerFixture) -> None:
        """Test __json_encode__ method failure when fallback enabled (covers lines 147-148)."""
        encoder = setup_encoder
        mocker.patch("kajson.json_encoder.IS_ENCODER_FALLBACK_ENABLED", True)

        test_obj = MockClassWithFailingJsonEncode("test_data")

        with warnings.catch_warnings(record=True) as w:
            warnings.simplefilter("always")
            result = encoder.default(test_obj)

            # Should fall back to __dict__ encoding
            assert result["data"] == "test_data"
            assert result["__class__"] == "MockClassWithFailingJsonEncode"
            assert len(w) == 1
            assert "Method __json_encode__() used for type" in str(w[0].message)

    def test_default_with_dict_fallback_success(self, setup_encoder: UniversalJSONEncoder) -> None:
        """Test default method with successful __dict__ fallback."""
        encoder = setup_encoder
        test_obj = MockClassWithDict("test", 42)
        result = encoder.default(test_obj)

        expected = {
            "name": "test",
            "value": 42,
            "__class__": "MockClassWithDict",
            "__module__": "tests.unit.test_json_encoder",
        }
        assert result == expected

    def test_default_all_methods_fail_raises_type_error(self, setup_encoder: UniversalJSONEncoder) -> None:
        """Test that TypeError is raised when all encoding methods fail (covers line 162)."""
        encoder = setup_encoder
        # Create an object that can't be encoded by any method
        test_obj = MockClassWithoutDict("test_data")

        with pytest.raises(TypeError) as excinfo:
            encoder.default(test_obj)

        assert f"Type {type(test_obj)} is not JSON serializable" in str(excinfo.value)

    def test_default_writes_real_class_over_hook_keys(self, setup_encoder: UniversalJSONEncoder) -> None:
        """A hook's own __class__ and __module__ keys are data: escaped, while the marker names the real class."""
        encoder = setup_encoder
        hook_dict: Dict[str, Any] = {
            "data": "test",
            "__class__": "CustomClass",
            "__module__": "custom.module",
        }

        class MockWithExistingMetadata:
            def __json_encode__(self) -> Dict[str, Any]:
                return hook_dict

        test_obj = MockWithExistingMetadata()
        result = encoder.default(test_obj)

        assert result == {
            "data": "test",
            "__kajson_escaped__": [["__class__", "CustomClass"], ["__module__", "custom.module"]],
            "__class__": "MockWithExistingMetadata",
            "__module__": "tests.unit.test_json_encoder",
        }
        # The dict the hook handed over is left as it was.
        assert hook_dict == {"data": "test", "__class__": "CustomClass", "__module__": "custom.module"}

    def test_default_does_not_write_into_hook_dict(self, setup_encoder: UniversalJSONEncoder) -> None:
        """The marker is added to a copy, never to the dict a hook returned."""
        encoder = setup_encoder
        hook_dict: Dict[str, Any] = {"data": "test"}

        class MockReturningSharedDict:
            def __json_encode__(self) -> Dict[str, Any]:
                return hook_dict

        result = encoder.default(MockReturningSharedDict())

        assert result == {"data": "test", "__class__": "MockReturningSharedDict", "__module__": "tests.unit.test_json_encoder"}
        assert hook_dict == {"data": "test"}

    def test_default_refuses_hook_returning_non_dict(self, setup_encoder: UniversalJSONEncoder) -> None:
        """A hook must return a dict."""
        encoder = setup_encoder

        class MockReturningList:
            def __json_encode__(self) -> list[int]:
                return [1, 2]

        with pytest.raises(UnijsonEncoderError, match="gave a list, where a dict is expected"):
            encoder.default(MockReturningList())

    def test_integration_with_json_dumps(self) -> None:
        """Test integration with json.dumps."""
        test_obj = MockClassWithJsonEncode("test_data")
        json_str = json.dumps(test_obj, cls=UniversalJSONEncoder)

        # Should be valid JSON
        result = json.loads(json_str)
        assert result["data"] == "test_data"
        assert result["__class__"] == "MockClassWithJsonEncode"
        assert result["__module__"] == "tests.unit.test_json_encoder"

    def test_object_module_detection_without_module_attribute(self, setup_encoder: UniversalJSONEncoder) -> None:
        """Test module detection when object raises AttributeError for __module__."""
        encoder = setup_encoder

        class MockNoModule(MockClassWithDict):
            """Subclass that raises AttributeError when __module__ is accessed."""

            @property  # type: ignore[override]
            def __module__(self) -> str:  # type: ignore[override]
                raise AttributeError("No __module__ attribute")

        test_obj = MockNoModule("test", 42)

        # Encode the object - this should trigger the fallback to _get_type_module,
        # which cannot read the class's module either and names no module part.
        result = encoder.default(test_obj)
        assert result["__module__"] == "builtins"

    def test_object_module_detection_main_handling(self, setup_encoder: UniversalJSONEncoder) -> None:
        """Test module detection with __main__ module handling - should preserve __main__."""
        encoder = setup_encoder
        # Create object with __main__ as module
        test_obj = MockClassWithDict("test", 42)
        # Modify the class's __module__ attribute to mimic objects defined in __main__
        test_obj.__class__.__module__ = "__main__"  # type: ignore[attr-defined]

        result = encoder.default(test_obj)
        # __main__ should be preserved as-is since decoder handles it via class registry fallback
        assert result["__module__"] == "__main__"

    def test_type_module_detection_with_builtin_types(self) -> None:
        """Built-in types are named in the builtins module, where the decoder finds them."""
        assert _get_type_module(int) == "builtins"
        assert _get_type_module(str) == "builtins"
        assert _get_type_module(list) == "builtins"
        assert _get_type_module(bytes) == "builtins"

    def test_type_module_detection_with_class_pattern(self) -> None:
        """Test _get_type_module with class pattern (covers lines 213-214)."""
        result = _get_type_module(MockClassWithDict)
        # Depending on the test runner, the module can be '__main__' or the actual test module path
        assert result in {"__main__", "tests.unit.test_json_encoder"}

    @pytest.mark.parametrize(
        ("type_repr", "expected_module"),
        [
            ("<class 'some.module.TypeName'>", "some.module"),
            ("<type 'some.module.TypeName'>", "some.module"),
            ("<class 'TypeName'>", "builtins"),
            ("<unknown 'SomeWeirdType'>", "builtins"),
        ],
    )
    def test_type_module_detection_from_type_repr(self, type_repr: str, expected_module: str) -> None:
        """A class whose __module__ is not a string has its module read from str(type)."""

        class ReprMeta(type):
            @override
            def __repr__(cls) -> str:
                return type_repr

        the_type = ReprMeta("TypeName", (), {"__module__": None})
        assert _get_type_module(the_type) == expected_module
