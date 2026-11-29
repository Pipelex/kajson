# Known Limitations

This page documents edge cases that kajson knowingly does not handle perfectly, and why we don't plan to fix them. Each one was weighed deliberately, and each section says what happens, which inputs reach it and how to avoid it where that is possible. In each case a fix would add complexity or raise design questions disproportionate to the benefit. They are recorded here so they can be revisited deliberately if circumstances change, instead of being rediscovered and churned on.

## Non-finite `utcoffset` values (NaN / Infinity) are rejected late

A datetime/timezone payload with `"utcoffset": NaN` or `Infinity` passes the decoder's numeric type check and only fails when constructing the `datetime.timedelta`. The failure is loud — it surfaces as a `KajsonDecoderError` (e.g. "function 'json_decode_datetime' failed: cannot convert float NaN...") — but the error message points at the timedelta conversion rather than naming the invalid wire value directly.

**Why we don't plan to fix it:** standard JSON forbids `NaN` and `Infinity` literals; only Python's permissive `json` parser can even produce these values. Rejecting them earlier would only sharpen the error message for a payload that no conforming JSON producer can emit. Revisit only if kajson ever grows a strict-JSON mode or such payloads show up in the wild.

## Keyless `ZoneInfo` instances (`ZoneInfo.from_file`) leak file paths into the wire format

A `ZoneInfo` built with `ZoneInfo.from_file(...)` has no IANA key, so `str()` of it falls back to its repr — which embeds the local file path. When such a tzinfo is attached to a datetime, the encoded payload discloses a host filesystem path and carries a grotesque tzinfo name. The instant is still preserved: decoding succeeds through the fixed-offset fallback. Relatedly, encoding a bare keyless `ZoneInfo` object (not attached to a datetime) writes `{"zone": null}`, which can never decode.

**Why we don't plan to fix it:** this is rare, advanced usage, and any fix raises design questions with no obviously right answer — should encoding raise instead? Should the payload store only the offset and silently drop the zone identity? Revisit if anyone actually uses `ZoneInfo.from_file` with kajson in practice.

## Rough error messages on some malformed-payload paths

Two malformed payloads produce correctly-wrapped but poorly-worded errors: a bare timezone payload missing its `"utcoffset"` field surfaces the raw `KeyError` text, and a time string missing its `.%f` fractional part surfaces a `list index out of range` message. In both cases the exception is a `KajsonDecoderError` — the failure is loud and no raw exception escapes — only the message quality is poor.

**Why we don't plan to fix it:** these payloads are never produced by kajson itself or any real producer; they only arise from hand-crafted or corrupted input. Dedicated validation guards just to improve the wording aren't worth the added code.

## A `time` with a named zone requires a timezone database to decode

A `datetime.time` carrying a named zone (`ZoneInfo`) has no defined UTC offset without a date, so its payload carries only the zone name — there is no offset to fall back on. Decoding it therefore requires a timezone database. This is a structural property of bare times, not a bug; in practice it always works because kajson depends on `tzdata`. See the [encoder reference](../api/encoder.md) for details on the wire format.

## `IntEnum`, `IntFlag`, `StrEnum` and other value-typed enum members come back as plain values

A plain `Enum` member is written with a class marker and decodes as that member. A member of an enum that is also an `int`, a `str` or a `float`, such as an `IntEnum`, an `IntFlag`, a `StrEnum`, a `class Color(str, Enum)` or a `class Ratio(float, Enum)`, is written as its bare value instead: `kajson.dumps(Priority.HIGH)` gives `3`, and `kajson.loads("3")` gives the int `3`, not the member. The decoded value still compares equal to the member, so nothing signals the change of type.

Where such a member sits in a field of a pydantic model or a pydantic dataclass typed with its enum, pydantic's validation turns the value back into the member, so the round trip of the model is exact. Two cases do not get the member back:

- **A strict pydantic model or dataclass** (`ConfigDict(strict=True)`) refuses the bare value, so decoding raises `KajsonDecoderError` ("Input should be an instance of …"). Marking the enum itself lax lets validation accept the value and rebuild the member while the rest of the model stays strict: `level: Priority = Field(strict=False)` for a field holding one member, and `levels: list[Annotated[Priority, Field(strict=False)]]` for a container, since a `Field(strict=False)` on a `list[Priority]` field does not reach its items.
- **Anything pydantic does not validate**: the member on its own, inside an untyped container such as a plain `list` or a value of a plain `dict`, or in a field of a standard-library `@dataclass` or a plain class, comes back as its value. A member used as a key of a plain `dict` comes back as a string, as every non-string JSON key does: `{Priority.HIGH: 1}` decodes as `{"3": 1}`, so a lookup by `Priority.HIGH` misses.

**Why we don't plan to change it:** Python's `json` encoder writes every `int`, `str` and `float` subclass natively and never offers it to kajson, so giving these members a marker would mean walking every value of every payload in Python before encoding, a cost paid by all callers for the benefit of a few. Writing the bare value also keeps these members readable by any JSON consumer, which is usually why an enum was made an `int` or a `str` in the first place, and it is the wire format existing payloads already carry. To keep the member, hold it in a pydantic field typed with its enum, or use a plain `Enum`. A plain `Flag` keeps a single member and a combination the class names (`RW = R | W`), but a combination it does not name, such as `Perm.R | Perm.X`, does not decode yet.
