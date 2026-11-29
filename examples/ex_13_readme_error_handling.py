#!/usr/bin/env python3
"""
README Error Handling Example

This example demonstrates how Kajson provides clear error messages
for validation issues when working with Pydantic models.
"""

from pydantic import BaseModel, Field, ValidationError

from kajson import kajson, kajson_manager


class Product(BaseModel):
    name: str
    price: float = Field(gt=0)  # Price must be positive


def main():
    print("=== README Error Handling Example ===\n")

    # First, show that valid data works
    valid_product = Product(name="Valid Widget", price=25.99)
    print(f"Valid product: {valid_product}")

    valid_json = kajson.dumps(valid_product)
    restored_valid = kajson.loads(valid_json)
    print(f"Valid product restored: {restored_valid}")
    print("✅ Valid data works perfectly!\n")

    # Invalid data
    json_str = '{"name": "Widget", "price": -10, "__class__": "Product", "__module__": "__main__"}'
    print(f"Attempting to load invalid JSON: {json_str}")

    try:
        product = kajson.loads(json_str)
    except kajson.KajsonDecoderError as exc:
        # kajson wraps the pydantic ValidationError, which names the field that failed
        assert isinstance(exc.__cause__, ValidationError), f"expected a validation failure, got: {exc}"
        print("✅ Validation failed as expected!")
        print("   Kajson caught the Pydantic validation error:")
        print("   → Price must be greater than 0 (got -10)")
        print("   This prevents invalid data from being silently accepted!")
    else:
        raise AssertionError(f"Invalid data was accepted: {product}")


if __name__ == "__main__":
    kajson_manager.KajsonManager()
    main()
