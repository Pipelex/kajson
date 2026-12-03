# Decoder API Reference

The decoder module provides classes and utilities for deserializing JSON back to Python objects with type reconstruction.

## UniversalJSONDecoder

The main decoder class that extends `json.JSONDecoder` to reconstruct original Python types.

### Class Definition

```python
class UniversalJSONDecoder(json.JSONDecoder):
    """Enhanced JSON decoder with support for type reconstruction"""
```

### Constructor

```python
def __init__(
    self,
    *args: Any,
    class_registry: ClassRegistryAbstract | None = None,
    safe: bool = False,
    importable_packages: Collection[str] = (),
    **kwargs: Any,
) -> None
```

The decoder takes kajson's own options as keyword arguments and passes every other argument to `json.JSONDecoder`, installing its own `object_hook`. Because the options are constructor arguments, `json.loads(s, cls=UniversalJSONDecoder, safe=True)` behaves like `kajson.loads(s, safe=True)`.

**Parameters:**

- `class_registry`: An explicit class registry, consulted first when a class marker is resolved
- `safe`: Refuse imports outside `importable_packages`, and classes that kajson would rebuild by calling their constructor with the payload's keys. See [Decoding Untrusted JSON](../guide/untrusted-json.md).
- `importable_packages`: Packages under which safe mode may import a module, matched on package boundaries. Only allowed with `safe=True`; kept as a `frozenset`.
- `strict` and the other arguments of `json.JSONDecoder`: unchanged. `strict` is the standard library's option controlling control characters inside strings; it is unrelated to safe mode.

**Raises:**

- `TypeError`: If `safe` is not a bool, or `importable_packages` is a single string or holds something other than strings
- `ValueError`: If a non-empty `importable_packages` is given without `safe=True`, or holds an entry that is not a dotted package name

### Methods

#### decode

```python
def decode(self, s: str) -> Any
```

Decode a JSON document to a Python object with type reconstruction.

**Parameters:**
- `s`: JSON string to decode

**Returns:** Reconstructed Python object

**Raises:**
- `JSONDecodeError`: For invalid JSON syntax
- `KajsonDecoderError`: For type reconstruction failures

### Class Methods

#### register

```python
@staticmethod
def register(
    obj_type: Type[T],
    decoding_function: Callable[[dict[str, Any]], T],
) -> None
```

Register a custom decoder function for a specific type. Registering a type again replaces its decoder. Registrations are process-wide, and they apply in safe mode too.

**Parameters:**
- `obj_type`: The Python type to register
- `decoding_function`: Function that reconstructs an instance from the payload's dict

**Raises:** `TypeError` if `obj_type` is not a class or `decoding_function` is not callable.

**Example:**

```python
from decimal import Decimal


def decode_decimal(data: dict) -> Decimal:
    if "__decimal__" not in data:
        raise ValueError("Invalid decimal data")
    return Decimal(data["__decimal__"])


kajson.UniversalJSONDecoder.register(Decimal, decode_decimal)
```

#### clear_decoders

```python
@classmethod
def clear_decoders(cls) -> None
```

Remove every registered decoder, kajson's built-in ones included. Meant for tests.

#### is_decoder_registered

```python
@classmethod
def is_decoder_registered(cls, obj_type: Type[Any]) -> bool
```

Whether a decoder is registered for `obj_type`.

#### get_registered_decoder

```python
@classmethod
def get_registered_decoder(cls, obj_type: Type[Any]) -> Callable[[dict[str, Any]], Any] | None
```

The decoder registered for `obj_type`, or `None`.

### Reserved Keys

Before reading a class marker, the decoder takes the `__kajson_escaped__` entry out of the JSON object, the list of `[key, value]` pairs the encoder writes for a dictionary's reserved keys (see [Reserved Keys in Data](encoder.md#reserved-keys-in-data)). Once the marker, if any, is removed, it puts those keys back, so a plain dictionary comes back with every key it had, and a registered decoder or `__json_decode__()` receives the keys the object's encoder returned. It does this in both the default mode and safe mode. An entry that is not a list of pairs, holds a key other than `__class__`, `__module__` and `__kajson_escaped__`, holds a key twice, or holds a key the object also holds outside it raises `KajsonDecoderError`.

## Built-in Decoders

Kajson includes built-in decoders for common types:

### DateTime Decoder

```python
def json_decode_datetime(obj_dict: Dict[str, Any]) -> datetime.datetime:
    """Decoder for datetimes (from module datetime)."""
    if datetime_str := obj_dict.get("datetime"):
        dt = datetime.datetime.strptime(datetime_str, "%Y-%m-%d %H:%M:%S.%f")
    else:
        raise KajsonDecoderError("Could not decode datetime from json: datetime field is required")

    tzinfo_value = obj_dict.get("tzinfo")
    utcoffset_seconds = obj_dict.get("utcoffset")
    if tzinfo_value is None and utcoffset_seconds is None:
        return dt
    dt = dt.replace(tzinfo=_decode_tzinfo(tzinfo_value, utcoffset_seconds))
    # ... offset reconciliation: see below
```

The tzinfo name is resolved through `_decode_tzinfo`: an IANA lookup via `ZoneInfo` (preserving DST semantics) with graceful degradation to a fixed-offset `datetime.timezone` built from the `utcoffset` field when the name cannot be resolved. The wire offset is then authoritative for the instant: when the resolved zone disagrees with it at the decoded wall time, the decoder restores `fold=1` for ambiguous DST fall-back times, and otherwise falls back to a fixed offset (a mislabeled name such as `timezone(timedelta(hours=1), "CET")`, or tz rules that changed since encoding) — the instant never silently shifts.

### Date Decoder

```python
def json_decode_date(obj_dict: Dict[str, str]) -> datetime.date:
    """Decoder for dates (from module datetime)."""
    # Split date string into parts and convert to integers
    year, month, day = map(int, obj_dict["date"].split("-"))
    return datetime.date(year, month, day)
```

### Time Decoder

```python
def json_decode_time(d: Dict[str, Any]) -> datetime.time:
    """Decoder for times (from module datetime)."""
    time_str = d.get("time")
    if not time_str:
        raise KajsonDecoderError("Could not decode time from json: time field is required")
    # Split time string into parts
    time_parts = time_str.split(":")
    hours = int(time_parts[0])
    minutes = int(time_parts[1])
    # Handle seconds and microseconds
    seconds_parts = time_parts[2].split(".")
    seconds = int(seconds_parts[0])
    microseconds = int(seconds_parts[1])

    tzinfo_value = d.get("tzinfo")
    utcoffset_seconds = d.get("utcoffset")
    tzinfo: Optional[datetime.tzinfo] = None
    if tzinfo_value is not None or utcoffset_seconds is not None:
        tzinfo = _decode_tzinfo(tzinfo_value, utcoffset_seconds, prefer_fixed_offset=True)

    return datetime.time(hours, minutes, seconds, microseconds, tzinfo=tzinfo)
```

For time payloads, a non-null `utcoffset` proves the original tzinfo was a fixed offset (a named zone on a bare time has no offset to encode), so the decoder builds the fixed offset directly instead of resolving the name through `ZoneInfo` — which would destroy the offset, since `time.utcoffset()` is `None` under a `ZoneInfo`.

### Timezone Decoders

```python
def json_decode_timezone(obj_dict: Dict[str, Any]) -> ZoneInfo:
    """Decoder for IANA named timezones (zoneinfo.ZoneInfo)."""
    # Raises KajsonDecoderError (pointing at tzdata) when no timezone database provides the key.


def json_decode_fixed_timezone(obj_dict: Dict[str, Any]) -> datetime.timezone:
    """Decoder for fixed-offset timezones (datetime.timezone, including timezone.utc)."""
    offset = datetime.timedelta(seconds=_validate_utcoffset_seconds(obj_dict["utcoffset"]))
    return _fixed_offset_timezone(offset, obj_dict.get("name"))
```

### Timedelta Decoder

`json_decode_timedelta` rebuilds a `timedelta` from the keyword arguments of its constructor: `days`, `seconds`, `microseconds`, `milliseconds`, `minutes`, `hours` and `weeks`. The encoder writes only `seconds`, the total number of seconds. Each value must be a number and not a bool. Any other key, a non-number, or a value the constructor rejects, such as one that overflows, raises `KajsonDecoderError`.

```python
{"seconds": 86400.0, "__class__": "timedelta", "__module__": "datetime"}
```

## Custom Decoder Implementation

### Basic Custom Decoder

```python
import kajson
from typing import Dict, Any


class Point:
    def __init__(self, x: float, y: float):
        self.x = x
        self.y = y

    def __eq__(self, other):
        return self.x == other.x and self.y == other.y


def decode_point(data: Dict[str, Any]) -> Point:
    if "__point__" not in data:
        raise ValueError("Not a Point object")
    return Point(data["x"], data["y"])


# Register the decoder
kajson.UniversalJSONDecoder.register(Point, decode_point)

# Now Point objects can be deserialized
json_str = '{"__point__": true, "x": 3.14, "y": 2.71}'
p = kajson.loads(json_str)
assert isinstance(p, Point)
```

### Decoder with Validation

```python
def decode_positive_int(data: Dict[str, Any]) -> PositiveInt:
    if "__positive_int__" not in data:
        raise ValueError("Not a PositiveInt object")

    value = data["__positive_int__"]
    if not isinstance(value, int) or value <= 0:
        raise ValueError(f"Invalid positive integer: {value}")

    return PositiveInt(value)


class PositiveInt:
    def __init__(self, value: int):
        if value <= 0:
            raise ValueError("Must be positive")
        self.value = value


kajson.UniversalJSONDecoder.register(PositiveInt, decode_positive_int)
```

### Decoder with Error Recovery

```python
def decode_with_fallback(data: Dict[str, Any]) -> Any:
    """Decoder that provides fallback for missing data"""
    try:
        if "__custom__" in data:
            # Try to reconstruct custom object
            return CustomClass(**data.get("fields", {}))
    except Exception as e:
        # Log error and return dict as fallback
        print(f"Failed to decode custom object: {e}")
        return data
```

## Advanced Decoding Patterns

### Recursive Type Decoding

```python
from typing import List, Optional, Dict, Any


class TreeNode:
    def __init__(self, value: Any, children: Optional[List["TreeNode"]] = None):
        self.value = value
        self.children = children or []


def decode_tree_node(data: Dict[str, Any]) -> TreeNode:
    if "__tree_node__" not in data:
        raise ValueError("Not a TreeNode")

    # Children will be automatically decoded recursively
    return TreeNode(value=data["value"], children=data.get("children", []))


kajson.UniversalJSONDecoder.register(TreeNode, decode_tree_node)
```

### Type-Safe Decoding

```python
from typing import TypeVar, Type

T = TypeVar("T")


def safe_decode(json_str: str, expected_type: Type[T]) -> T:
    """Decode with type checking"""
    result = kajson.loads(json_str)

    if not isinstance(result, expected_type):
        raise TypeError(f"Expected {expected_type.__name__}, got {type(result).__name__}")

    return result


# Usage
user_json = '{"name": "Alice", "__class__": "User", "__module__": "__main__"}'
user = safe_decode(user_json, User)  # Type-checked
```

### Polymorphic Decoding

```python
from abc import ABC, abstractmethod


class Shape(ABC):
    @abstractmethod
    def area(self) -> float:
        pass


class Circle(Shape):
    def __init__(self, radius: float):
        self.radius = radius

    def area(self) -> float:
        return 3.14159 * self.radius**2


class Rectangle(Shape):
    def __init__(self, width: float, height: float):
        self.width = width
        self.height = height

    def area(self) -> float:
        return self.width * self.height


def decode_shape(data: Dict[str, Any]) -> Shape:
    """Decode different shape types"""
    if "radius" in data:
        return Circle(data["radius"])
    elif "width" in data and "height" in data:
        return Rectangle(data["width"], data["height"])
    else:
        raise ValueError("Unknown shape type")


# The marker always names the object's real class, so register the decoder for each one
for shape_class in (Circle, Rectangle):
    kajson.UniversalJSONDecoder.register(shape_class, decode_shape)
```

## Integration with Pydantic

### Custom Pydantic Decoding

```python
from pydantic import BaseModel, ValidationError


class StrictUser(BaseModel):
    name: str
    age: int

    @classmethod
    def __json_decode__(cls, data: dict) -> "StrictUser":
        """Custom decoding with extra validation"""
        # Pre-process data
        if "age" in data and data["age"] < 0:
            data["age"] = 0  # Fix negative ages

        try:
            return cls(**data)
        except ValidationError as e:
            # Custom error handling
            raise KajsonDecoderError(f"Invalid user data: {e}")
```

## Error Handling in Decoders

### Comprehensive Error Handling

```python
def robust_decode(data: Dict[str, Any]) -> Any:
    """Decoder with comprehensive error handling"""
    try:
        # Check for required fields
        if "__type__" not in data:
            raise ValueError("Missing type information")
        
        type_name = data["__type__"]
        
        # Validate type
        if type_name not in ALLOWED_TYPES:
            raise ValueError(f"Unknown type: {type_name}")
        
        # Reconstruct object
        obj_class = ALLOWED_TYPES[type_name]
        return obj_class(**data.get("fields", {}))
        
    except KeyError as e:
        raise KajsonDecoderError(f"Missing required field: {e}")
    except TypeError as e:
        raise KajsonDecoderError(f"Type error during reconstruction: {e}")
    except Exception as e:
        # Log unexpected errors
        logger.error(f"Unexpected decoding error: {e}")
        raise KajsonDecoderError(f"Failed to decode object: {e}")
```

### Decoder with Logging

```python
import logging

logger = logging.getLogger(__name__)


def logged_decode(data: Dict[str, Any]) -> Any:
    """Decoder that logs all operations"""
    logger.debug(f"Decoding data: {data}")

    try:
        result = perform_decode(data)
        logger.debug(f"Successfully decoded: {type(result).__name__}")
        return result
    except Exception as e:
        logger.error(f"Decoding failed: {e}", exc_info=True)
        raise
```

## Performance Optimization

### Cached Decoders

```python
from functools import lru_cache


@lru_cache(maxsize=256)
def get_decoder_for_type(type_name: str) -> Optional[Callable]:
    """Cache decoder lookups for performance"""
    for type_class, decoder in kajson.UniversalJSONDecoder._decoders.items():
        if type_class.__name__ == type_name:
            return decoder
    return None
```

### Batch Decoding

```python
def decode_batch(json_strings: List[str]) -> List[Any]:
    """Efficiently decode multiple JSON strings"""
    results = []
    errors = []
    
    for i, json_str in enumerate(json_strings):
        try:
            results.append(kajson.loads(json_str))
        except Exception as e:
            errors.append((i, str(e)))
    
    if errors:
        logger.warning(f"Failed to decode {len(errors)} items")
    
    return results
```

## See Also

- [Encoder API](encoder.md) - Corresponding encoder documentation
- [kajson Module API](kajson.md) - Main module functions
- [Error Handling Guide](../guide/error-handling.md) - Handling decoder errors
