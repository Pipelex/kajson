# SPDX-FileCopyrightText: © 2025-2026 Evotis S.A.S.
# SPDX-License-Identifier: Apache-2.0

import inspect
from typing import Any, Optional

from kajson.class_registry import ClassRegistry
from kajson.class_registry_abstract import ClassRegistryAbstract


class TestClassRegistryAbstract:
    """Test suite for ClassRegistryAbstract to verify its abstract behavior."""

    def test_all_methods_are_abstract(self):
        """Test that all expected methods are defined as abstract methods."""
        abstract_methods = ClassRegistryAbstract.__abstractmethods__

        expected_methods = {
            "setup",
            "teardown",
            "register_class",
            "unregister_class",
            "unregister_class_by_name",
            "register_classes_dict",
            "register_classes",
            "get_class",
            "get_required_class",
            "get_required_subclass",
            "get_required_base_model",
            "has_class",
            "has_subclass",
            "get_classes_dict",
        }

        assert abstract_methods == expected_methods

    def test_method_signatures(self):
        """Test that abstract methods have the correct signatures."""
        # Test setup method
        setup_method = getattr(ClassRegistryAbstract, "setup")
        setup_sig = inspect.signature(setup_method)
        assert list(setup_sig.parameters.keys()) == ["self"]
        assert setup_sig.return_annotation is None

        # Test teardown method
        teardown_method = getattr(ClassRegistryAbstract, "teardown")
        teardown_sig = inspect.signature(teardown_method)
        assert list(teardown_sig.parameters.keys()) == ["self"]
        assert teardown_sig.return_annotation is None

        # Test register_class method
        register_class_method = getattr(ClassRegistryAbstract, "register_class")
        register_class_sig = inspect.signature(register_class_method)
        params = register_class_sig.parameters
        assert "self" in params
        assert "class_type" in params
        assert "name" in params
        assert "should_warn_if_already_registered" in params
        assert params["name"].default is None
        assert params["should_warn_if_already_registered"].default is True
        assert register_class_sig.return_annotation is None

        # Test get_class method
        get_class_method = getattr(ClassRegistryAbstract, "get_class")
        get_class_sig = inspect.signature(get_class_method)
        params = get_class_sig.parameters
        assert "self" in params
        assert "name" in params
        assert get_class_sig.return_annotation == Optional[type[Any]]

        # Test register_classes_in_folder method
        # register_folder_method = getattr(ClassRegistryAbstract, "register_classes_in_folder")
        # register_folder_sig = inspect.signature(register_folder_method)
        # params = register_folder_sig.parameters
        # assert "self" in params
        # assert "folder_path" in params
        # assert "base_class" in params
        # assert "is_recursive" in params
        # assert "is_include_imported" in params
        # assert params["base_class"].default is None
        # assert params["is_recursive"].default is True
        # assert params["is_include_imported"].default is False

        # We're just verifying the methods exist and are callable
        # Docstrings are optional for abstract methods

    def test_type_annotations_present(self):
        """Test that type annotations are properly defined for abstract methods."""
        # Check method annotations via inspection
        for method_name in ["get_class", "get_required_class", "has_class", "has_subclass"]:
            method = getattr(ClassRegistryAbstract, method_name)
            sig = inspect.signature(method)
            assert sig.return_annotation is not inspect.Signature.empty

    def test_concrete_implementation_follows_abstract_interface(self):
        """Test that ClassRegistry properly implements the abstract interface."""
        # Verify ClassRegistry is a subclass of ClassRegistryAbstract
        assert issubclass(ClassRegistry, ClassRegistryAbstract)

        # Create instance to test interface compliance
        registry = ClassRegistry()
        assert isinstance(registry, ClassRegistryAbstract)

        # Test that all abstract methods are implemented
        for method_name in ClassRegistryAbstract.__abstractmethods__:
            assert hasattr(registry, method_name)
            method = getattr(registry, method_name)
            assert callable(method)

    def test_abstract_class_method_signatures_match_concrete(self):
        """Test that concrete implementation maintains abstract method signatures."""
        for method_name in ClassRegistryAbstract.__abstractmethods__:
            abstract_method = getattr(ClassRegistryAbstract, method_name)
            concrete_method = getattr(ClassRegistry, method_name)

            abstract_sig = inspect.signature(abstract_method)
            concrete_sig = inspect.signature(concrete_method)

            # Parameter names should match (excluding 'self')
            abstract_params = list(abstract_sig.parameters.keys())[1:]  # Skip 'self'
            concrete_params = list(concrete_sig.parameters.keys())[1:]  # Skip 'self'

            assert abstract_params == concrete_params, f"Parameter mismatch in {method_name}"
