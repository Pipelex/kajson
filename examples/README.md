# Kajson Examples

This directory contains runnable Python examples demonstrating all the features of Kajson. Each example is self-contained and can be run independently.

## Examples from Documentation

### Basic Usage Examples
- **ex_01_basic_pydantic_serialization.py** - Basic Pydantic model with datetime serialization
- **ex_08_readme_basic_usage.py** - Shows the problem with standard JSON and how Kajson solves it

### Complex Nested Models
- **ex_02_nested_models_mixed_types.py** - BlogPost with Comment models, timedelta support
- **ex_09_readme_complex_nested.py** - Complex nested structures with metadata

### Custom Type Support
- **ex_03_custom_classes_json_hooks.py** - Point class using `__json_encode__`/`__json_decode__` hooks
- **ex_11_readme_custom_hooks.py** - Vector class with custom JSON hooks
- **ex_04_registering_custom_encoders.py** - Register Decimal and Path type encoders
- **ex_10_readme_custom_registration.py** - Advanced custom type registration

### Mixed Type Handling
- **ex_05_mixed_types_lists.py** - Lists containing different types (Task, datetime, dict, list, time)
- **ex_12_readme_mixed_types.py** - Complex mixed-type data structures with timedelta

### Error Handling
- **ex_06_error_handling_validation.py** - Pydantic validation error handling
- **ex_13_readme_error_handling.py** - Clear error messages for validation failures

### Integration Examples
- **ex_07_drop_in_replacement.py** - Using Kajson as a drop-in replacement for standard json

## Development and Testing Examples

- **ex_14_dynamic_class_registry.py** - When and why to use the class registry for dynamic classes
- **ex_15_pydantic_subclass_polymorphism.py** - Polymorphism with Pydantic models: subclass preservation during serialization
- **ex_16_generic_models.py** - Generic Pydantic models with type parameters, preserved through serialization
- **ex_17_polymorphism_with_enums.py** - Polymorphic models with enum fields: subclass types and enum members both preserved

## Running the Examples

Each example can be run independently:

```bash
# Run a specific example
python examples/ex_01_basic_pydantic_serialization.py

# Or run from the examples directory
cd examples
python ex_01_basic_pydantic_serialization.py
```

## Example Output

Each example includes:
- ✅ Clear success indicators
- 🔍 Type checking demonstrations
- 📊 Before/after comparisons
- 💡 Explanatory comments

## Requirements

All examples require:
- Python 3.10+
- kajson (installed in development mode)
- pydantic (for BaseModel examples)

The examples use only standard library imports plus kajson and pydantic, making them easy to run and understand. 