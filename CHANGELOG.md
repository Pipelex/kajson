# Changelog

## [v0.10.1] - 2026-12-29

### Added
- **Daily dependency canary**: a scheduled workflow installs the newest dependency versions kajson's declared ranges allow, runs the test suite on every supported Python and uses the built wheel in a clean environment, so a dependency release that breaks a fresh `pip install kajson` is noticed within a day. `CONTRIBUTING.md` says what to do when it is red. The library's own code is the same as in v0.10.0.

## [v0.10.0] - 2026-12-03

### Changed
- **The marker always names the real class (Breaking)**: the encoder writes `__class__` and `__module__` from the object's own class every time, even when the object's attributes include a `__module__`, and a `__class__` or `__module__` key that a registered encoding function, a `__json_encode__()` method or an object's `__dict__` returns is kept as data, which the decoding side gets back, instead of replacing the marker. To share one encoding function between related types, register it, and a decoder, for each type.

### Fixed
- **Dictionaries keep every key through a round trip**: a dict holding `__class__`, `__module__` or `__kajson_escaped__`, at any depth, in a list, in a model field or returned by a `default` callback, now decodes as the dict that was encoded, in both the default and safe modes, where it used to decode incorrectly or fail to decode. The encoder moves those keys into one `__kajson_escaped__` entry, a list of `[key, value]` pairs that the decoder puts back, and JSON without such keys is written as before; a malformed `__kajson_escaped__` entry raises `KajsonDecoderError`.
- **Builtin types are marked with the `builtins` module**: an object of a builtin type encoded by a registered function, such as a `bytes` or a `set`, is marked with `__module__` set to `builtins`, where it was marked with an empty module name that the decoder could not resolve.

## [v0.9.1] - 2026-11-29

### Changed
- **Documentation of value-typed enums**: the Known Limitations page says that an `IntEnum`, `IntFlag`, `StrEnum` or other `int`-, `str`- or `float`-valued enum member is encoded as its bare value and decodes as that value, that a field of a pydantic model or pydantic dataclass typed with the enum gets the member back, and that a strict model needs the enum marked `Field(strict=False)`, on the field or on a container's items.

### Fixed
- **Duplicate-registration log of `ClassRegistry`**: registering a class a second time under its default name now logs `Class '<name>' already exists in registry` with the class's name, where it logged `Class 'None' already exists in registry`.

## [v0.9.0] - 2026-11-20

### Added
- **Safe decoding mode**: `loads()`, `load()` and `UniversalJSONDecoder` take `safe=True` for JSON you did not write yourself. A class marker can then cause an import only inside the packages named in the new `importable_packages` argument, and kajson rebuilds only pydantic models and dataclasses, enums, its built-in standard library types and classes with a registered decoder or `__json_decode__`, using that one strategy with no constructor fallback. A plain class, a stdlib dataclass, a pydantic class or enum whose `__init__`, `__new__`, `model_validate` or metaclass is overridden (pydantic-settings' `BaseSettings` among them), and a pydantic class whose fields hold such a class or an `ImportString` are refused with `KajsonDecoderError` before any of their code runs. Safe-mode error messages leave out the payload's values. Safe mode is off by default, it also applies when a decoder subclass calls `_apply_decoder_strategies`, and the new guide page "Decoding Untrusted JSON" says what it does not cover.

### Changed
- **Malformed class markers raise `KajsonDecoderError` (Breaking)**: in both modes, a `__class__` without a `__module__`, a marker whose names are not strings, a generic name whose base class is missing, a name that resolves to something other than a class, and an enum payload whose `_name_` is unhashable now raise `KajsonDecoderError` instead of a bare `KeyError`, `TypeError` or `AttributeError`. A generic name whose base class is missing from a loaded module is now looked up in the global class registry before the error, as a plain name already was. Error messages quote the class and module names a marker gives and cut very long ones.
- **`timedelta` has a registered decoder (Breaking)**: a `timedelta` is rebuilt from the constructor's keyword arguments by a registered decoder, and a payload with an unknown key, a value that is not a number, a bool or a value that overflows now raises `KajsonDecoderError` instead of coming back as a plain dict. Its messages count the unknown keys and leave the values out.
- **An `AttributeError` inside `__json_decode__` raises (Breaking)**: it raises `KajsonDecoderError` like any other failure of the hook, where the decoder used to swallow it and fall back to calling the class's constructor.
- **Documentation**: the README's security section, the user guide and the API reference describe safe mode, and the guide's advice on untrusted data uses it; the API reference gives `loads()` and `load()` their real signatures with `class_registry`, and documents the decoder and encoder class methods that exist (`clear_decoders`, `is_decoder_registered`, `get_registered_decoder` and their encoder counterparts) in place of `unregister` and `get_registered_types`, which never did.

## [v0.8.0] - 2026-11-19

### Changed
- **Documentation's dynamic-class examples**: the README's "Dynamic Class Registry" section, the class-registry guide, the examples page and `ex_14_dynamic_class_registry.py` build their dynamic classes with pydantic's `create_model` instead of executing source code, and the guide now says that a class description received from another system should arrive as data, which the receiving side turns into a class itself, never as Python source to execute. The guide's plugin-system example registers each class under the name the decoder looks up.

### Removed
- **`class_source_code` on `loads()` and `load()` (Breaking)**: kajson no longer executes Python source to build the classes it decodes, so passing `class_source_code` now raises `TypeError`. Build the classes yourself, for example with `pydantic.create_model`, and pass them in a `class_registry`.

## [v0.7.4] - 2026-11-06

### Changed
- **Development Python**: the repository pins its development interpreter in `.python-version`, which holds 3.11, and `make install` builds `.venv` on it, so a `.venv` that drifted to another Python returns to the pin on the next `make install`. `PYTHON_VERSION=<version> make install` now rebuilds an existing `.venv` on the version it asks for, where it used to leave `.venv` on its old interpreter without a word, and each job of the CI matrix checks that it ran on the Python version it names. Development tooling only; the published package does not change.

### Security
- **`docs` extra**: pins mkdocs-material 9.7.7, past its search-suggestion XSS advisory, which also lets pymdown-extensions move past its path-traversal and ReDoS advisories.
- **Development lockfile**: locks certifi 2026.10.23, which drops the emSign root certificates whose intermediate CA keys were compromised; certifi reaches the lock only through the `docs` extra's requests, so the published package's dependencies do not change.

## [v0.7.3] - 2026-10-08

### Changed
- **Documentation:** The README, which is also the PyPI page, and the documentation site's home and credits pages now say Pipelex methods run as an MCP for chatbots, as a webapp for people, or via API for your software, naming who each way of running a method is for.

## [v0.7.2] - 2026-09-24

### Changed
- **Documentation:** The README, which is also the PyPI page, and the documentation site's home and credits pages now describe Pipelex as the reference runtime for MTHDS, the open standard for AI methods, with a link to its product page: MTHDS is the language, and Pipelex is the runtime that runs the methods written in it.

## [v0.7.1] - 2026-08-30

### Fixed
- **Codebase:** Fixed an `IndexError` in `ClassRegistry.register_classes_dict()` when passing an empty dictionary; seeding with an empty collection is now a safe no-op, matching `register_classes()`. Callers that guard the call site against an empty dict can drop the guard.
- **Pipelines:** Hardened the PyPI publish GitHub Actions workflow against Sigstore outages. The GitHub Release and its distribution artifacts are now created *before* signing, so a signing failure can no longer cost a published version its release and tag; the Sigstore action is bumped to `v3.5.0` (SHA-pinned) and marked `continue-on-error: true`, emitting a warning with re-run instructions if it fails; the signature upload is scoped to the `.sigstore.json` bundles so `--clobber` cannot delete the freshly attached distributions; and the re-run that recovers a missing signature actually works — the release step edits an existing release instead of failing, and the `build` job reuses the distributions an earlier attempt already stored rather than producing a second build, so the files GitHub serves and Sigstore attests are the exact bytes PyPI published. Rebuilding could not promise that: `[build-system] requires` names no hatchling version, so a backend release landing between two attempts would change the output of the same commit. PyPI's `skip-existing` is scoped to re-runs (`github.run_attempt > 1`): on a first attempt an unbumped push to `main` must still fail at PyPI, since letting it through would carry it into the release job and replace an existing tag's artifacts with a build of a newer commit. The release job now also refuses outright to touch a release whose tag names a different commit than the one being built, which closes the same hole on the re-run path — where the attempt counter alone cannot tell a recovery from a re-run of a duplicate-version failure. That check fails closed: only a `404` or `422` from the GitHub API counts as "this version is not tagged yet", so an outage, a rate limit or a bad token stops the job instead of being read as permission to proceed.

### Changed
- **Tooling:** Pinned `ruff` to an exact version (`==0.16.4`), replacing the `>=0.6.8` floor, to ensure consistent behavior between the CLI and the VS Code extension — Ruff 0.16 lints `pyproject.toml` itself, and a pre-0.16 binary parsed it as Python source and painted phantom `invalid-syntax` diagnostics. Dev-only dependency; no shipped behavior changes.
- **Documentation:** Reformatted all Python code examples in `README.md` and `docs/` to follow the project's Ruff formatting rules (line length, trailing commas, quote styles) without altering behavior.

### Removed
- **Editor config:** Removed the invalid `ruff.configuration` setting from `.vscode/settings.json`, which passed a CLI flag (`--config=pyproject.toml`) instead of a file path and was silently ignored.

## [v0.7.0] - 2026-06-10

### Fixed
- **Aware datetimes now decode without an external timezone database.** kajson serialized timezone-aware datetimes into a format its own decoder could not read on hosts with neither system tz files (`/usr/share/zoneinfo`) nor the `tzdata` package — e.g. uv-managed python-build-standalone interpreters on bare containers, or Windows. Decoding any aware datetime (including plain UTC) raised `KajsonDecoderError` wrapping `ZoneInfoNotFoundError`. Two complementary fixes: (1) `tzdata` is now a declared dependency, so a tz database is always available; (2) the wire format is now self-sufficient — see below.
- **Fixed-offset timezones round-trip.** `datetime.timezone` tzinfos (e.g. from `datetime.fromisoformat("...+02:00")`) encoded as non-IANA names like `"UTC+02:00"` that decode could never resolve, so they failed on every host regardless of tzdata. They now round-trip correctly, preserving custom names passed to the `timezone` constructor. Legacy payloads carrying `"UTC+02:00"`-style names (which never decoded before) now decode too.
- **`datetime.time` with `datetime.timezone` tzinfo is serializable.** `json_encode_time` embedded the raw tzinfo object instead of a string; a `time` at `timezone.utc` raised `TypeError` at encode time. The time codec now uses the same name + offset wire format as the datetime codec. Legacy time payloads (nested ZoneInfo dict) still decode.
- **DST fall-back (`fold=1`) datetimes keep their instant.** The wire offset is authoritative when decoding: for an ambiguous wall time the decoder restores the fold the encoder saw, and when a tzinfo name contradicts the offset (a fixed offset labeled with an IANA key like `timezone(timedelta(hours=1), "CET")` — `CET` is a real tzdata key — or tz rules that changed since encoding) it falls back to the fixed offset, name preserved. Previously such payloads silently decoded to a different instant. The same reasoning fixes aware `time` values: a non-null offset on a time payload proves a fixed-offset origin, so the name is never resolved through `ZoneInfo` (which would destroy the offset).

### Added
- **Self-sufficient timezone wire format.** Datetime and time payloads now carry an additive `utcoffset` field (seconds) alongside the tzinfo name. Decoding prefers the named zone (`ZoneInfo`) to preserve DST semantics — reconciled against the authoritative wire offset, see above — special-cases `"UTC"`/offset-0 to `datetime.timezone.utc` with zero tz-database dependence, and degrades gracefully to a fixed-offset `datetime.timezone` (keeping the original name) when the name cannot be resolved. One inherent exception: a `datetime.time` with a named zone (`ZoneInfo`) has no defined offset without a date, so its payload carries only the name and decoding it still requires a timezone database. Old payloads (no `utcoffset` field) still decode. New payloads decode on older kajson versions for datetimes (the extra key is ignored), with two exceptions: a `time` with a `ZoneInfo` tzinfo now encodes the zone as a string, which kajson <= 0.6.0 cannot decode (it expected a nested tzinfo object), and bare `datetime.timezone` payloads decode as plain dicts on old versions (they had no decoder for them). In a mixed-version fleet, upgrade consumers before producers.
- **Encoder/decoder for `datetime.timezone`.** Bare fixed-offset timezone objects (including `timezone.utc`) now serialize and round-trip.
- **CI coverage for tz-database-less hosts.** The test suite runs a second time with `PYTHONTZPATH=/nonexistent`, plus an in-process fixture simulates the complete absence of any tz database (system files and `tzdata` package).

### Changed
- **`tzdata` is now a runtime dependency.** Consumers that added `tzdata` themselves to work around the decode failure (e.g. pipelex) can drop it once they bump their kajson pin.
- **`"UTC"` decodes to `datetime.timezone.utc`** instead of `ZoneInfo("UTC")`. The instant and offset are identical; only the tzinfo object type changes.

### Security
- **Refreshed dev/docs lockfile pins to clear all open Dependabot alerts** (urllib3, idna, pymdown-extensions, pytest, Pygments). None of these affected kajson's runtime surface — the package's only runtime dependencies are `pydantic` and `tzdata`; the flagged packages come in through the `dev` and `docs` extras.

## [v0.6.0] - 2026-05-29

### Added
- **Pydantic dataclass decoding:** `UniversalJSONDecoder` now reconstructs pydantic dataclasses through their pydantic validator. Previously a pydantic dataclass only survived deserialization via the untested generic constructor catch-all, and a malformed payload silently fell through to a raw `dict`. The decoder now has an explicit pydantic-dataclass branch (after the `Enum` / `BaseModel` branches) that validates the payload and raises `KajsonDecoderError` loudly on any validation or construction failure (including exceptions raised by a dataclass `__post_init__`, which pydantic does not wrap into a `ValidationError`). Nested `BaseModel` fields, `Optional` fields, lists of pydantic dataclasses, `timedelta` fields, `@pydantic_dataclass(slots=True)` instances, and subclass type preservation all round-trip correctly. Known limitations: (1) a `field(init=False)` attribute set imperatively to a value that diverges from its default is not preserved across a round-trip, because decoding reconstructs through the constructor and pydantic silently ignores `init=False` kwargs; (2) a field declared with `Field(alias=...)` does not round-trip — the encoder writes the Python field name while the constructor expects the alias unless `populate_by_name=True`; the same gap exists for `BaseModel` instances and will be addressed by a future release that aligns the encoder and decoder for both paths.
- **`dataclasses.fields()` encoder fallback:** The universal encoder now falls back to `dataclasses.fields()` when an object exposes no `__dict__` (e.g. slots dataclasses), so slotted dataclasses serialize via their declared fields instead of failing as "not JSON serializable".

### Security
- **Decoder error messages no longer include the raw payload.** Validation failures for `BaseModel`, `RootModel`, `Enum`, and pydantic dataclasses previously embedded the full `the_dict` (and the constructed `base_model_obj` / `root_model_obj`) in both the raised `KajsonDecoderError` and the debug log, which could leak secret-bearing sibling fields (passwords, tokens, API keys) when a single field failed validation. The chained pydantic `ValidationError` (accessible via `__cause__`) still carries the specific offending value for debugging.

## [v0.5.0] - 2026-05-04

### Added
- **`ClassRegistryAbstract.get_classes_dict()`:** New abstract method (with implementation in `ClassRegistry`) that returns a snapshot dict of all registered classes by name. The returned dict is a copy, so mutations do not affect the registry. Useful for pre-seeding a scoped registry from another one.

### Changed
- **Breaking:** Subclasses of `ClassRegistryAbstract` must now implement `get_classes_dict()`.

## [v0.4.2] - 2026-04-02

### Fixed
- **Global Registry Fallback:** When a class's `__module__` points to a loaded module (e.g. `builtins`) but the class isn't found in it, the decoder now falls through to the global `KajsonManager` registry before raising an error. Previously this raised immediately, causing deserialization failures for `exec()`-generated classes registered only in the global registry.

## [v0.4.1] - 2026-04-02

### Added
 - **Class Source Code Support:** Added a `class_source_code` parameter to `kajson.loads()` and `kajson.load()`, enabling deserialization of BaseModel subclasses defined in raw Python source code. The source is exec'd and discovered classes are registered automatically. When combined with an explicit `class_registry`, the registry takes priority.

## [v0.4.0] - 2026-03-30

### Added
 - **Class Registry Support:** Added an optional `class_registry` parameter to `kajson.loads()` and `kajson.load()`, enabling resolution of dynamically generated classes by checking a provided registry before falling back to `sys.modules`.
 - **Python 3.14 Support:** Added official support, CI testing, and package classifiers for Python 3.14 (including prereleases).
 - **CI/Agent Makefile Targets:** Added `agent-check` and `agent-test` targets to the `Makefile` to streamline CI pipeline execution.

### Changed
 - **Python Version Support:** The minimum required Python version has been increased from 3.9 to **3.10**. Python 3.9 support, CI testing, and classifiers have been removed. All documentation, examples, and package metadata have been updated accordingly.
 - **CI Pipeline Updates:** Updated GitHub Actions workflows to use `actions/setup-python@v5`, adjusted the testing matrix to cover Python 3.10–3.14, and simplified the CLA workflow to use a direct Personal Access Token instead of dynamically generating a GitHub App token.
 - **Decoder Refactoring:** Extracted `_apply_decoder_strategies` method in `UniversalJSONDecoder` for cleaner, more maintainable decoding logic.
 - **Copyright Updates:** Updated copyright notices across the codebase to 2025–2026.

### Fixed
 - **Dynamic Class Decoding:** Fixed decoding of dynamically generated classes (which often default to `__module__ = 'builtins'`) by prioritizing the explicit `class_registry` over the `sys.modules` fallback.
 - **Type Checking:** Added a missing type cast for `RootModel` instantiation in `UniversalJSONDecoder` to satisfy strict type checkers.

## [v0.3.2] - 2025-11-24

### 🚀 New Features

- **GitHub Issue Templates**: Added bug report, feature request, and general issue templates to GitHub repository for better issue management
- **API Documentation**: Added KajsonManager API reference documentation (Issue #26)

### 📝 Changes

- **Makefile Updates**: Renamed 'doc' targets to 'docs', including 'docs-check' and 'docs-deploy' for better consistency
- **UniversalJSONEncoder Cleanup**: Removed unused logger from UniversalJSONEncoder class (Issue #27)
- **Performance Fix**: In json_encoder.py, in _get_type_module(), the regex compilation should be at the module level (#28)

### 🔒 Security

- **Documentation**: Added security considerations section to README regarding deserializing untrusted JSON data

## [v0.3.1] - 2025-07-10

- Fix documentation URL in `pyproject.toml`
- Add GHA for doc deploy

## [v0.3.0] - 2025-07-09

- Making `KajsonManager` a proper Singleton using `MetaSingleton`

## [v0.2.4] - 2025-06-30

- Automatic changelog in Github Release

## [v0.2.3] - 2025-06-26

- Better handle enums including in pydantic BaseModels

## [v0.2.2] - 2025-06-26

### 🚀 New Features

- **Generic Pydantic Models**: Comprehensive support for generic models with type parameters (`Container[T]`, `KeyValueStore[K, V]`, etc.) with enhanced class registry that automatically handles generic type resolution and fallback to base classes
- **Cross-Platform DateTime**: Enhanced datetime encoding with 4-digit year formatting for better cross-platform compatibility

### 📚 New Examples

- `ex_15_pydantic_subclass_polymorphism.py`: Demonstrates polymorphic APIs, plugin architectures, and mixed collections with preserved subclass types
- `ex_16_generic_models.py`: Showcases single/multiple type parameters, nested generics, and bounded generic types

### 🏗️ Core Improvements

- **Automatic Metadata Handling**: Built-in encoders now automatically receive `__class__` and `__module__` metadata, simplifying custom encoder implementation
- **Generic Type Resolution**: JSON decoder now handles generic class names by intelligently falling back to base classes
- **Timezone Support**: Fixed missing timezone encoder/decoder registration for `ZoneInfo` objects
- **Simplified Encoders**: Removed manual metadata from built-in encoders (datetime, date, time, timedelta, timezone)

### 📖 Documentation

- **Expanded README**: Added compatibility matrix, migration guide, architecture overview, and comprehensive use cases
- **Enhanced API Docs**: Updated encoder/decoder documentation with automatic metadata handling examples
- **Examples Documentation**: New detailed examples with polymorphism and generic models patterns

### 🧪 Testing

- **Integration Tests**: Added comprehensive test suites for generic models and subclass polymorphism
- **DateTime Tests**: Enhanced datetime/timezone round-trip testing with edge cases and complex structures
- **Class Registry Tests**: Improved test coverage for dynamic class scenarios


## [v0.2.1] - 2025-06-24

- Added the last missing example & doc: using the class registry to handle dynamic classes from distributed systems and runtime generation
- Fixed markdown of overview docs

## [v0.2.0] - 2025-06-23

- Test coverage 100%
- New integration tests
- New examples in `examples/` directory, used as e2e tests
- Full documentation in `docs/` directory
- MkDocs deployed on GitHub pages: [https://pipelex.github.io/kajson/](https://pipelex.github.io/kajson/) 

## [v0.1.6] - 2025-01-02

- Introduced `ClassRegistryAbstract` (ABC) for dependency injection of ClassRegistry
- Added `KajsonManager` for better lifecycle management
- Changed default Python version to 3.11 (still requires Python >=3.9)
- Updated Pydantic dependency from exact version `==2.10.6` to minimum version `>=2.10.6`
- Code cleanup and removal of unused components, most notably the `sandbox_manager`

## [v0.1.5] - 2025-06-02

- Switch from `poetry` to `uv`
- The python required version is now `>=3.9`

## [v0.1.4] - 2025-05-25

- Remove inappropriate VS Code settings

## [v0.1.3] - 2025-05-16

- Addind `test_serde_union_discrim`

## [v0.1.2] - 2025-05-16

- Added pipelex github repository in `README.md`

## [v0.1.1] - 2025-05-12

- Fix description, `project.urls` and some other fields of `pyproject.toml`
- fix allowlist of CLA GHA

## [v0.1.0] - 2025-05-12

- Initial release 🎉
