# SPDX-FileCopyrightText: © 2025-2026 Evotis S.A.S.
# SPDX-License-Identifier: Apache-2.0

from typing import Any, Dict, List, Optional, Type

from typing_extensions import override

from kajson.class_registry import ClassRegistry
from kajson.class_registry_abstract import ClassRegistryAbstract
from kajson.kajson_manager import KAJSON_LOGGER_CHANNEL_NAME, KajsonManager


class TestKajsonManager:
    def test_initialization_default_values(self):
        """Test initialization with default values."""
        # The conftest.py fixture already created an instance with defaults
        manager = KajsonManager.get_instance()

        # Test that defaults were used
        assert manager.logger_channel_name == KAJSON_LOGGER_CHANNEL_NAME
        assert isinstance(KajsonManager.get_class_registry(), ClassRegistry)

    def test_initialization_custom_values(self):
        """Test initialization with custom values."""
        custom_logger_name = "custom.logger"
        custom_registry = ClassRegistry()

        # Teardown the existing instance first
        KajsonManager.teardown()

        KajsonManager(logger_channel_name=custom_logger_name, class_registry=custom_registry)

        # Verify the custom values were set
        manager = KajsonManager.get_instance()
        assert manager.logger_channel_name == custom_logger_name
        assert KajsonManager.get_class_registry() is custom_registry

    def test_get_class_registry_creates_if_needed(self):
        """Test get_class_registry creates an instance if none exists."""
        KajsonManager.teardown()

        # get_class_registry should create a new instance if none exists
        retrieved_registry = KajsonManager.get_class_registry()
        assert retrieved_registry is not None
        assert isinstance(retrieved_registry, ClassRegistry)

    def test_custom_class_registry_abstract(self):
        """Test with custom ClassRegistryAbstract implementation."""

        class MockClassRegistry(ClassRegistryAbstract):
            def __init__(self):
                self.classes: Dict[str, Type[Any]] = {}

            @override
            def setup(self) -> None:
                pass

            @override
            def teardown(self) -> None:
                self.classes.clear()

            @override
            def register_class(
                self,
                class_type: Type[Any],
                name: Optional[str] = None,
                should_warn_if_already_registered: bool = True,
            ) -> None:
                self.classes[name or class_type.__name__] = class_type

            @override
            def unregister_class(self, class_type: Type[Any]) -> None:
                pass

            @override
            def unregister_class_by_name(self, name: str) -> None:
                pass

            @override
            def register_classes_dict(self, classes: Dict[str, Type[Any]]) -> None:
                pass

            @override
            def register_classes(self, classes: List[Type[Any]]) -> None:
                pass

            @override
            def get_class(self, name: str) -> Optional[Type[Any]]:
                return self.classes.get(name)

            @override
            def get_required_class(self, name: str) -> Type[Any]:
                return self.classes[name]

            @override
            def get_required_subclass(self, name: str, base_class: Type[Any]) -> Type[Any]:
                return self.classes[name]

            @override
            def get_required_base_model(self, name: str) -> Type[Any]:
                return self.classes[name]

            @override
            def has_class(self, name: str) -> bool:
                return name in self.classes

            @override
            def has_subclass(self, name: str, base_class: Type[Any]) -> bool:
                return name in self.classes

            @override
            def get_classes_dict(self) -> Dict[str, Type[Any]]:
                return dict(self.classes)

        mock_registry = MockClassRegistry()

        # Teardown the existing instance first
        KajsonManager.teardown()
        KajsonManager(class_registry=mock_registry)

        # Test that the custom registry is used
        retrieved_registry = KajsonManager.get_class_registry()
        assert retrieved_registry is mock_registry

        # Test functionality with custom registry
        retrieved_registry.register_class(str, "String")
        assert retrieved_registry.has_class("String")

    def test_teardown_and_reinitialization(self):
        """Test teardown works correctly and allows reinitialization."""
        # Get the existing instance (from conftest.py)
        manager1 = KajsonManager.get_instance()

        # get_instance should return the singleton instance
        assert KajsonManager.get_instance() is manager1

        # Teardown should clear the instance
        KajsonManager.teardown()

        # After teardown, get_instance should create a new instance
        manager2 = KajsonManager.get_instance()
        assert manager2 is not manager1

        # New instance should be available via get_instance
        assert KajsonManager.get_instance() is manager2

    def test_singleton_behavior_after_teardown(self):
        """Test that singleton behavior is maintained after teardown and recreation."""
        # Start clean
        KajsonManager.teardown()

        # Create instance with custom values
        custom_name = "first.logger"
        manager1 = KajsonManager(logger_channel_name=custom_name)

        # Subsequent calls should return the same instance
        manager2 = KajsonManager(logger_channel_name="should.be.ignored")
        assert manager1 is manager2
        assert manager1.logger_channel_name == custom_name

        # Teardown and recreate
        KajsonManager.teardown()
        new_custom_name = "second.logger"
        manager3 = KajsonManager(logger_channel_name=new_custom_name)

        # Should be a different instance with new values
        assert manager3 is not manager1
        assert manager3.logger_channel_name == new_custom_name

    def test_metaclass_singleton_prevents_reinitialization(self):
        """Test that the metaclass prevents reinitialization of the singleton."""
        # Start clean
        KajsonManager.teardown()

        # Create instance with custom values
        custom_name = "original.logger"
        custom_registry = ClassRegistry()
        manager1 = KajsonManager(logger_channel_name=custom_name, class_registry=custom_registry)

        # Get the original values
        original_name = manager1.logger_channel_name
        original_registry = manager1._class_registry

        # Attempt to create another instance with different values
        # This should return the same instance without calling __init__ again
        manager2 = KajsonManager(logger_channel_name="new.logger", class_registry=ClassRegistry())

        # Should be the same instance
        assert manager1 is manager2

        # Values should remain unchanged (no reinitialization occurred)
        assert manager1.logger_channel_name == original_name
        assert manager1._class_registry is original_registry
