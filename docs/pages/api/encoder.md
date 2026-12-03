# Encoder API Reference

The encoder module provides classes and utilities for serializing Python objects to JSON with extended type support.

## UniversalJSONEncoder

The main encoder class that extends `json.JSONEncoder` to handle additional Python types.

### Class Definition

```python
class UniversalJSONEncoder(json.JSONEncoder):
    """Enhanced JSON encoder with support for custom types"""
```

### Constructor

```python
def __init__(
    self,
    *,
    skipkeys: bool = False,
    ensure_ascii: bool = False,
    check_circular: bool = True,
    allow_nan: bool = True,
    sort_keys: bool = False,
    indent: int | str | None = None,
    separators: tuple[str, str] | None = None,
    default: Callable[[Any], Any] | None = None
) -> None
```

**Parameters:** Same as `json.JSONEncoder`

### Methods

#### default

```python
def default(self, obj: Any) -> Any
```

Override this method to provide custom serialization for objects that the standard encoder cannot handle.

**Parameters:**
- `obj`: Object to encode

**Returns:** JSON-serializable representation of the object

**Example:**

```python
class MyEncoder(kajson.UniversalJSONEncoder):
    def default(self, obj):
        if isinstance(obj, MyCustomClass):
            return {"custom": obj.to_dict()}
        return super().default(obj)
```

### Class Methods

#### register

```python
@staticmethod
def register(
    obj_type: Type[T],
    encoding_function: Callable[[T], dict[str, Any]],
) -> None
```

Register a custom encoder function for a specific type.

**Parameters:**
- `obj_type`: The Python type to register
- `encoding_function`: Function that converts instances of `obj_type` to a dict

**Example:**

```python
from decimal import Decimal


def encode_decimal(value: Decimal) -> dict:
    return {"__decimal__": str(value), "precision": value.as_tuple().exponent}


kajson.UniversalJSONEncoder.register(Decimal, encode_decimal)
```

#### clear_encoders

```python
@classmethod
def clear_encoders(cls) -> None
```

Remove every registered encoder, kajson's built-in ones included. Meant for tests.

#### is_encoder_registered

```python
@classmethod
def is_encoder_registered(cls, obj_type: Type[Any]) -> bool
```

Whether an encoder is registered for `obj_type`.

#### get_registered_encoder

```python
@classmethod
def get_registered_encoder(cls, obj_type: Type[Any]) -> Callable[[Any], dict[str, Any]] | None
```

The encoder registered for `obj_type`, or `None`.

## Built-in Encoders

Kajson includes built-in encoders for common types:

### DateTime Encoder

```python
def json_encode_datetime(datetime_value: datetime.datetime) -> Dict[str, Any]:
    """Encoder for datetimes (from module datetime)."""
    tzinfo = str(datetime_value.tzinfo) if datetime_value.tzinfo else None
    # Ensure year is always formatted as 4 digits for cross-platform compatibility
    datetime_str = (
        f"{datetime_value.year:04d}-{datetime_value.month:02d}-{datetime_value.day:02d} "
        f"{datetime_value.hour:02d}:{datetime_value.minute:02d}:{datetime_value.second:02d}.{datetime_value.microsecond:06d}"
    )
    return {"datetime": datetime_str, "tzinfo": tzinfo, "utcoffset": _offset_to_seconds(datetime_value.utcoffset())}
```

The `utcoffset` field (seconds) makes the wire format self-sufficient: the decoder prefers resolving the tzinfo name through `ZoneInfo` (preserving DST semantics), special-cases `"UTC"` to `datetime.timezone.utc`, and falls back to a fixed-offset `datetime.timezone` when the name cannot be resolved — so aware datetimes decode even on hosts without a timezone database.

### Date Encoder

```python
def json_encode_date(d: datetime.date) -> Dict[str, str]:
    """Encoder for dates (from module datetime)."""
    return {"date": str(d)}
```

### Time Encoder

```python
def json_encode_time(t: datetime.time) -> Dict[str, Any]:
    """Encoder for times (from module datetime)."""
    tzinfo = str(t.tzinfo) if t.tzinfo else None
    return {"time": t.strftime("%H:%M:%S.%f"), "tzinfo": tzinfo, "utcoffset": _offset_to_seconds(t.utcoffset())}
```

Note: a `time` with a named zone (`ZoneInfo`) has no defined UTC offset without a date, so its payload carries only the zone name — decoding it requires a timezone database (always available since kajson depends on `tzdata`).

### Timedelta Encoder

```python
def json_encode_timedelta(t: datetime.timedelta) -> Dict[str, float]:
    """Encoder for timedeltas (from module datetime)."""
    return {"seconds": t.total_seconds()}
```

### Timezone Encoders

```python
def json_encode_timezone(t: ZoneInfo) -> Dict[str, Any]:
    """Encoder for timezones (using zoneinfo from Python 3.9+)."""
    return {"zone": t.key}


def json_encode_fixed_timezone(t: datetime.timezone) -> Dict[str, Any]:
    """Encoder for fixed-offset timezones (datetime.timezone, including timezone.utc)."""
    return {"name": str(t), "utcoffset": _offset_to_seconds(t.utcoffset(None))}
```

## Automatic Metadata Handling

**Important:** You'll notice that the built-in encoders above don't include `__class__` and `__module__` fields in their returned dictionaries. This is because `UniversalJSONEncoder` adds these metadata fields itself to enable object reconstruction during decoding.

### How It Works

When you register an encoder function, the `UniversalJSONEncoder` will:

1. Call your encoder function to get the data dictionary
2. Add the `__class__` and `__module__` fields, always naming the object's real class and module
3. Use these fields during decoding to reconstruct the original object type

### Example

```python
# Your encoder function
def encode_point(point: Point) -> Dict[str, Any]:
    return {"x": point.x, "y": point.y}  # No __class__ or __module__ needed


# What gets serialized automatically:
# {
#     "x": 3.14,
#     "y": 2.71,
#     "__class__": "Point",      # Added automatically
#     "__module__": "__main__"   # Added automatically
# }
```

### The Keys Your Encoder Returns Are Data

The encoder never takes the marker from the dictionary an encoding function, a `__json_encode__()` method or an object's `__dict__` gives. If that dictionary holds a `__class__` or `__module__` key, kajson keeps it as data, under the escape entry described in [Reserved Keys in Data](#reserved-keys-in-data), and writes the marker of the object's real class beside it. The decoder hands your decoding function the dictionary your encoder returned, keys included.

To use one encoding function for several related types, register it for each of them, along with a decoder for each:

```python
def encode_shape(shape: Union[Circle, Rectangle]) -> Dict[str, Any]:
    return {"area": shape.area(), "dimensions": shape.dimensions()}


for shape_class in (Circle, Rectangle):
    kajson.UniversalJSONEncoder.register(shape_class, encode_shape)
```

## Reserved Keys in Data

A JSON object holding `__class__` is read back as a class marker, so the encoder makes sure no dictionary that is data reaches the JSON with one. Every dictionary it writes as data, a plain `dict` at any depth or the dictionary built for an object, has its reserved keys, `__class__`, `__module__` and `__kajson_escaped__`, moved into one `__kajson_escaped__` entry, a list of `[key, value]` pairs:

```python
kajson.dumps({"name": "x", "__class__": "Foo"})
# {"name": "x", "__kajson_escaped__": [["__class__", "Foo"]]}
```

A `default` callback passed to `kajson.dumps` or `kajson.dump` replaces kajson's own encoding, as it does in the standard library, so the objects it handles get no marker, and the dictionaries it returns are escaped the same way. The decoder takes that entry out of every JSON object, reads the marker, if any, from what remains, and puts the keys back, so the dictionary comes back with every key it had. JSON that holds no reserved key outside the markers is written exactly as before.

Escaping needs a walk over the dictionaries, lists and tuples in Python, whereas the standard library writes them in C. So `encode()`, which `kajson.dumps` uses, first encodes the object without walking, then checks the result for reserved keys beyond the markers it wrote, and only when it finds one encodes the object again with escaping. In that case the encoding functions and `__json_encode__()` methods of the objects it holds run twice, so keep them free of side effects. `iterencode()`, which `kajson.dump` uses, always escapes as it goes.

## Custom Encoder Implementation

### Basic Custom Encoder

```python
import kajson
from typing import Any, Dict


class Point:
    def __init__(self, x: float, y: float):
        self.x = x
        self.y = y


def encode_point(point: Point) -> Dict[str, Any]:
    return {"__point__": True, "x": point.x, "y": point.y}


# Register the encoder
kajson.UniversalJSONEncoder.register(Point, encode_point)

# Now Point objects can be serialized
p = Point(3.14, 2.71)
json_str = kajson.dumps(p)
```

### Encoder with Validation

```python
def encode_positive_int(value: int) -> Dict[str, Any]:
    if value <= 0:
        raise ValueError(f"Expected positive integer, got {value}")
    return {"__positive_int__": value}


class PositiveInt:
    def __init__(self, value: int):
        if value <= 0:
            raise ValueError("Must be positive")
        self.value = value


kajson.UniversalJSONEncoder.register(PositiveInt, lambda pi: encode_positive_int(pi.value))
```

### Conditional Encoding

```python
import os


def encode_path(path: Path) -> Dict[str, Any]:
    """Encode path with additional metadata"""
    result = {"__path__": str(path)}

    # Add metadata if path exists
    if path.exists():
        result.update({"exists": True, "is_file": path.is_file(), "is_dir": path.is_dir(), "size": path.stat().st_size if path.is_file() else None})
    else:
        result["exists"] = False

    return result
```

## Advanced Encoding Patterns

### Recursive Type Encoding

```python
from typing import List, Optional


class TreeNode:
    def __init__(self, value: Any, children: Optional[List["TreeNode"]] = None):
        self.value = value
        self.children = children or []


def encode_tree_node(node: TreeNode) -> Dict[str, Any]:
    return {
        "__tree_node__": True,
        "value": node.value,
        "children": node.children,  # Recursively encoded
    }


kajson.UniversalJSONEncoder.register(TreeNode, encode_tree_node)

# Create tree
root = TreeNode("root", [TreeNode("child1", [TreeNode("grandchild1")]), TreeNode("child2")])

# Serialize entire tree
json_str = kajson.dumps(root)
```

### Encoder with Type Hints

```python
from typing import TypeVar, Generic

T = TypeVar("T")


class Box(Generic[T]):
    def __init__(self, value: T):
        self.value = value
        self.type_name = type(value).__name__


def encode_box(box: Box) -> Dict[str, Any]:
    return {"__box__": True, "value": box.value, "type_hint": box.type_name}


kajson.UniversalJSONEncoder.register(Box, encode_box)
```

## Performance Considerations

### Caching Encoders

```python
from functools import lru_cache


@lru_cache(maxsize=128)
def get_encoder_for_type(type_class: Type) -> Optional[Callable]:
    """Cache encoder lookups for performance"""
    return kajson.UniversalJSONEncoder._encoders.get(type_class)
```

### Bulk Registration

```python
# Register multiple types at once
encoders = {
    IPv4Address: lambda ip: {"__ipv4__": str(ip)},
    IPv6Address: lambda ip: {"__ipv6__": str(ip)},
    UUID: lambda u: {"__uuid__": str(u)},
    Path: lambda p: {"__path__": str(p)},
}

for type_class, encoder in encoders.items():
    kajson.UniversalJSONEncoder.register(type_class, encoder)
```

## Error Handling in Encoders

### Safe Encoding Pattern

```python
def safe_encode(value: Any) -> Dict[str, Any]:
    """Encoder with comprehensive error handling"""
    try:
        # Validate input
        if value is None:
            return {"__null__": True}

        # Perform encoding
        result = {"__type__": type(value).__name__, "data": str(value)}

        # Validate output
        if not isinstance(result, dict):
            raise TypeError("Encoder must return a dict")

        return result

    except Exception as e:
        # Log error and re-raise
        print(f"Encoding error for {type(value)}: {e}")
        raise
```

## Integration with Pydantic

Kajson automatically handles Pydantic models, but you can customize the encoding:

```python
from pydantic import BaseModel


class User(BaseModel):
    id: int
    name: str
    internal_field: str = "secret"

    def __json_encode__(self) -> dict:
        """Custom encoding that excludes internal fields"""
        data = self.model_dump()
        data.pop("internal_field", None)
        return data
```

## See Also

- [Decoder API](decoder.md) - Corresponding decoder documentation
- [kajson Module API](kajson.md) - Main module functions
- [Custom Types Guide](../guide/custom-types.md) - Tutorial on adding custom types
