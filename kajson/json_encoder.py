# SPDX-FileCopyrightText: © 2018 Bastien Pietropaoli
# SPDX-FileCopyrightText: © 2025-2026 Evotis S.A.S.
# SPDX-License-Identifier: Apache-2.0

"""
Copyright (c) 2018 Bastien Pietropaoli

Licensed under the Apache License, Version 2.0 (the "License");
you may not use this file except in compliance with the License.
You may obtain a copy of the License at

    http://www.apache.org/licenses/LICENSE-2.0

Unless required by applicable law or agreed to in writing, software
distributed under the License is distributed on an "AS IS" BASIS,
WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
See the License for the specific language governing permissions and
limitations under the License.

All additions and modifications are Copyright (c) 2025 Evotis S.A.S.
"""

from __future__ import annotations

import copy
import dataclasses
import json
import re
import warnings
from collections.abc import Callable, Iterator
from typing import Any, ClassVar, TypeVar, cast

from typing_extensions import override

from kajson.exceptions import UnijsonEncoderError
from kajson.reserved_keys import CLASS_KEY, ESCAPE_KEY, MODULE_KEY, escape_reserved_keys

IS_ENCODER_FALLBACK_ENABLED = False
FALLBACK_MESSAGE = " Trying something else."


T = TypeVar("T")


class UniversalJSONEncoder(json.JSONEncoder):
    """
    A universal JSON encoder for Python objects. This encoder will work with
    simple custom objects by default and can automatically take into account methods
    `__json_encoder__()` defined in custom classes if implemented correctly. Those
    methods should return a dictionnary (with only strings as keys) and take only
    `self` as an argument.

    In addition, it is possible to register functions for types over which you have
    no control (standard / external library types). For this, use static method
    `UniversalJSONEncoder.register()`.

    The encoder adds attributes `__module__` and `__class__` to the resulting JSON
    objects to enable the identification of the object from which they were constructed.
    It always writes them from the object's real class and module. Every dict it writes
    as data, a plain dict at any depth or the dict an encoding function, a
    `__json_encode__()` method or the object's `__dict__` gives, keeps every key through
    a round trip: its reserved keys (`__class__`, `__module__` and `__kajson_escaped__`)
    are moved into one `__kajson_escaped__` entry, a list of `[key, value]` pairs, which
    the decoder puts back. So a `__class__` or `__module__` key an encoding function
    returns is data, not the object's marker.

    How to use this class:
        `json.dumps(obj, cls=UniversalJSONEncoder)`
                        OR
        `kajson.dumps(obj)`
    """

    # The registered encoding functions:
    _encoders: ClassVar[dict[type[Any], Callable[[Any], dict[str, Any]]]] = {}

    # Set only on the copy that `encode()` runs first, which does not escape (see `encode()`):
    _optimistic_pass: _OptimisticPass | None = None

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        """Take the arguments of `json.JSONEncoder`.

        A `default` callback given here replaces `default()`, as in `json.JSONEncoder`;
        kajson then writes no marker for the objects it encodes, and escapes the reserved
        keys of the dicts it returns, so they round-trip as data like any other dict.
        """
        super().__init__(*args, **kwargs)
        callback = self.__dict__.get("default")
        if callback is not None:
            # `json.JSONEncoder` stores the callback as an instance attribute shadowing the method; wrap it in place.
            self.__dict__["default"] = _EscapingCallback(callback, check_circular=self.check_circular)

    @staticmethod
    def register(obj_type: type[T], encoding_function: Callable[[T], dict[str, Any]]) -> None:
        """
        Register a function as an encoder for the provided type/class. The provided
        encoder should take a single argument (the object to serialise) and return
        a JSON serialisable dictionnary (by the standard of this serialiser).
        Passing a new encoding function to a type already registered will overwrite
        the previously registered encoding function.
        Args:
            type (obj_type): The type to be encoded by the provided encoder. Can be
                easily obtained by simply providing a class directly.
            encoding_function (function): The function to use as an encoder for the
                provided type. Takes a single argument, a returns a dictionnary.
        """
        if not isinstance(obj_type, type):  # pyright: ignore[reportUnnecessaryIsInstance]
            raise ValueError("Expected a type/class, a %s was passed instead." % type(obj_type))
        if not callable(encoding_function):
            raise ValueError("Expected a function, a %s was passed instead." % type(encoding_function))

        UniversalJSONEncoder._encoders[obj_type] = encoding_function

    @classmethod
    def clear_encoders(cls) -> None:
        """Clear all registered encoders. Primarily for testing purposes."""
        cls._encoders.clear()

    @classmethod
    def is_encoder_registered(cls, obj_type: type[Any]) -> bool:
        """Check if an encoder is registered for the given type. Primarily for testing purposes."""
        return obj_type in cls._encoders

    @classmethod
    def get_registered_encoder(cls, obj_type: type[Any]) -> Callable[[Any], dict[str, Any]] | None:
        """Get the registered encoder for the given type. Primarily for testing purposes."""
        return cls._encoders.get(obj_type)

    @override
    def encode(self, o: Any) -> str:
        """Encode the given object to a JSON string, escaping the reserved keys of its data.

        Escaping needs a walk over every dict, list and tuple in Python, whereas the
        standard encoder writes them in C. So the object is first encoded by a copy of
        this encoder that does not walk them and counts the markers it writes. When the
        result holds no `__class__` or `__module__` key beyond those markers and no
        `__kajson_escaped__` key, no data held a reserved key and that result is final.
        Otherwise the object is encoded again with escaping, so in that case the encoding
        hooks of the objects it holds run twice.
        """
        optimistic_pass = _OptimisticPass()
        optimistic_encoder = copy.copy(self)
        optimistic_encoder._optimistic_pass = optimistic_pass
        text = json.JSONEncoder.encode(optimistic_encoder, o)
        if optimistic_pass.found_no_reserved_key(text):
            return text
        return json.JSONEncoder.encode(self, o)

    @override
    def iterencode(self, o: Any, _one_shot: bool = False) -> Iterator[str]:
        """Encode the given object in chunks, escaping the reserved keys of every dict it holds as data.

        `json.dump()` goes through this method directly, and `encode()` through it.
        """
        if self._optimistic_pass is None:
            o = escape_reserved_keys(o, check_circular=self.check_circular)
        return super().iterencode(o, _one_shot)

    # argument must be named "o" to override the default method
    @override
    def default(self, o: Any) -> dict[str, Any]:
        """
        Extends the default behaviour of the default JSON encoder. It will try
        the different methods to encode the provided object in the following order:
         - Default JSON encoder (for known types)
         - Registered encoding function (if one is found)
         - `__json_encode__()` as provided by the custom class (if it's found)
         - Use the default __dict__ property of the object (for custom classes)
        The reserved keys of the resulting dict, and of every plain dict inside its
        values, are escaped, then the marker of the object's real class is added.
        Args:
            o (object): The object to serialise.
        Return:
            dict - A dictionnary of JSON serialisable objects.
        Raises:
            TypeError - If none of the methods worked.
        """
        obj: Any = o
        # Default JSON encoder:
        try:
            return cast(dict[str, Any], json.JSONEncoder.default(self, obj))
        except TypeError:
            pass

        already_encoded = False
        # Whether `the_dict` was built here, so it may be changed in place:
        owns_dict = False
        the_dict: dict[str, Any] = {}

        # Use a registered encoding function:
        if type(obj) in UniversalJSONEncoder._encoders:
            try:
                the_dict = UniversalJSONEncoder._encoders[type(obj)](obj)
                already_encoded = True
            except Exception as exc:
                func_name = UniversalJSONEncoder._encoders[type(obj)].__name__
                error_msg = f"Encoding function {func_name} used for type '{type(obj)}' raised an exception: {exc}."
                if IS_ENCODER_FALLBACK_ENABLED:
                    warnings.warn(error_msg + FALLBACK_MESSAGE)
                else:
                    raise UnijsonEncoderError(error_msg) from exc

        # Trying to use __json_encode__():
        if not already_encoded:
            try:
                the_dict = obj.__json_encode__()  # type: ignore
                already_encoded = True
            except AttributeError:  # No method __json_encode__() found
                pass
            except Exception as exc:
                error_msg = f"Method __json_encode__() used for type '{type(obj)}' raised an exception."
                if IS_ENCODER_FALLBACK_ENABLED:
                    warnings.warn(error_msg + FALLBACK_MESSAGE)
                else:
                    raise UnijsonEncoderError(error_msg) from exc

        # Trying the default __dict__ attribute:
        if not already_encoded:
            try:
                # Filter out problematic attributes that can't be serialized
                the_dict = {}
                for k, v in obj.__dict__.items():
                    # Skip callable objects that can't be serialized
                    if callable(v):
                        continue
                    # Handle __objclass__ specially to avoid circular references
                    if k == "__objclass__":
                        # Store as a string reference instead of the actual class
                        the_dict[k] = f"{v.__module__}.{v.__qualname__}"
                        continue
                    # Keep everything else
                    the_dict[k] = v
                already_encoded = True
                owns_dict = True
            except AttributeError:
                pass

        # Fallback for dataclass instances without a __dict__ (e.g. slots=True).
        # Detection via hasattr (not dataclasses.is_dataclass) and field walking via a
        # helper keep pyright's TypeGuard narrowing from leaking into the metadata block.
        if not already_encoded and hasattr(obj, "__dataclass_fields__"):
            the_dict = _encode_dataclass_fields(obj)
            already_encoded = True
            owns_dict = True

        # If nothing worked, raise an exception like the default JSON encoder would:
        if not already_encoded:
            raise TypeError(f"Type {type(obj)} is not JSON serializable. Value: {obj}")

        if not isinstance(the_dict, dict):  # pyright: ignore[reportUnnecessaryIsInstance]
            msg = f"Encoding of type '{type(obj)}' gave a {type(the_dict).__name__}, where a dict is expected."
            raise UnijsonEncoderError(msg)

        optimistic_pass = self._optimistic_pass
        encoded: dict[str, Any]
        if optimistic_pass is not None:
            # The first pass of `encode()` only notes whether escaping is needed and counts the markers.
            if CLASS_KEY in the_dict or MODULE_KEY in the_dict or ESCAPE_KEY in the_dict:
                optimistic_pass.saw_reserved_key = True
            optimistic_pass.marker_count += 1
            encoded = the_dict
        else:
            # The keys of the dict are data: escape the reserved ones, here and in every plain dict inside it.
            encoded = cast(dict[str, Any], escape_reserved_keys(the_dict, check_circular=self.check_circular))
        if encoded is the_dict and not owns_dict:
            # Never write the marker into a dict an encoding function or `__json_encode__()` handed over.
            encoded = dict(the_dict)

        # Add the metadata used to reconstruct the object, always from its real class:
        encoded[CLASS_KEY] = str(obj.__class__.__name__)
        encoded[MODULE_KEY] = _get_object_module(obj)

        return encoded


#########################################################################################
#########################################################################################
#########################################################################################


class _OptimisticPass:
    """What the first, non-escaping pass of `UniversalJSONEncoder.encode()` saw."""

    __slots__ = ("marker_count", "saw_reserved_key")

    def __init__(self) -> None:
        # How many objects were given a `__class__` and `__module__` marker:
        self.marker_count = 0
        # Whether a dict built for an object already held a reserved key:
        self.saw_reserved_key = False

    def found_no_reserved_key(self, text: str) -> bool:
        """Whether the JSON written by the pass holds no reserved key outside the markers it added.

        A key is always written as a quoted JSON string, so every `__class__` or `__module__`
        key in `text` is an occurrence of `"__class__"` or `"__module__"`. Inside a string
        value, a quote is written escaped, so the only other occurrence is a string value
        equal to the key's name, which merely sends the object to the escaping pass.
        """
        if self.saw_reserved_key:
            return False
        if _QUOTED_ESCAPE_KEY in text:
            return False
        return text.count(_QUOTED_CLASS_KEY) == self.marker_count and text.count(_QUOTED_MODULE_KEY) == self.marker_count


class _EscapingCallback:
    """A `default` callback given to the encoder, whose results are escaped as data."""

    __slots__ = ("_callback", "_check_circular")

    def __init__(self, callback: Callable[[Any], Any], *, check_circular: bool) -> None:
        self._callback = callback
        self._check_circular = check_circular

    def __call__(self, o: Any) -> Any:
        return escape_reserved_keys(self._callback(o), check_circular=self._check_circular)


_QUOTED_CLASS_KEY = json.dumps(CLASS_KEY)
_QUOTED_MODULE_KEY = json.dumps(MODULE_KEY)
_QUOTED_ESCAPE_KEY = json.dumps(ESCAPE_KEY)


def _encode_dataclass_fields(obj: Any) -> dict[str, Any]:
    """Build a kajson-compatible field dict from a dataclass instance.

    Uses ``dataclasses.fields()`` so slots=True instances (which have no ``__dict__``)
    serialize the same as regular dataclasses. Isolating this in a helper keeps
    pyright's TypeGuard narrowing of ``obj`` from leaking back into the caller.
    """
    result: dict[str, Any] = {}
    for the_field in dataclasses.fields(obj):
        field_value = getattr(obj, the_field.name)
        if callable(field_value):
            continue
        result[the_field.name] = field_value
    return result


def _get_object_module(obj: Any) -> str:
    """
    Get the name of the module from which the given object was created.
    Args:
        obj (object): Any object.
    Return:
        str - The name of the module from which the given object was created.
    """
    try:
        module_name = str(obj.__module__)
    except AttributeError:
        module_name = _get_type_module(obj.__class__)
    # Keep __main__ as is - the decoder will handle it via class registry fallback
    return module_name

    # Remark 1: Builtin objects don't have a __module__ attribute.
    # Remark 2: inspect.getmodule(obj) should work but it doesn't.


# Expressions used to find module names (compiled once at import time):
__class_expression = re.compile(r"^<class '([a-zA-Z0-9._]*)'>")
__type_expression = re.compile(r"^<type '([a-zA-Z0-9._]*)'>")


def _get_type_module(the_type: type[Any]) -> str:
    """
    Get the name of the module containing the given type.
    Args:
        t (type): The type for which the module is requested.
    Return:
        str - The name of the module containing the given type, `builtins` for a builtin type.
    """
    # A class names its module in `__module__`, `builtins` for a builtin type:
    module_name = getattr(the_type, "__module__", None)
    if isinstance(module_name, str) and module_name:
        return module_name

    # Otherwise (a class that overrides `__module__`, say):
    # 1) Extract the dotted name of the type from str(type).
    # 2) Get the chain of submodules separated by dots.
    # 3) Join them together while getting rid of the last one, the type's own name.
    the_type_str = str(the_type)
    search_result = __class_expression.search(the_type_str) or __type_expression.search(the_type_str)
    if search_result:
        module_name = ".".join(search_result.group(1).split(".")[:-1])
        # A name with no module part is a builtin:
        return module_name or "builtins"
    return "builtins"
