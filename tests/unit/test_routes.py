from typing import override

import pytest
from dmr import modify

from dmr_controller_group import get, post
from dmr_controller_group.exceptions import RouteConfigurationError
from tests.fixtures.controllers import PydanticGroup


def test_duplicate_pair_reports_both_handlers() -> None:
    class Duplicate(PydanticGroup):
        @post("approve/")
        def first(self) -> str:
            return "first"

        @post("approve/")
        def second(self) -> str:
            return "second"

    with pytest.raises(RouteConfigurationError, match=r"POST 'approve/': .*first and .*second"):
        Duplicate.as_urls()


def test_conflicting_names() -> None:
    class Example(PydanticGroup):
        @get("", name="first")
        def first(self) -> str:
            return ""

        @post("", name="second")
        def second(self) -> str:
            return ""

    with pytest.raises(RouteConfigurationError, match="Conflicting URL names"):
        Example.as_urls()


def test_override_requires_redecoration() -> None:
    class Base(PydanticGroup):
        @get("")
        def action(self) -> str:
            return "base"

    class Child(Base):
        @override
        def action(self) -> str:  # pyright: ignore[reportIncompatibleVariableOverride]
            return "child"

    with pytest.raises(RouteConfigurationError, match="repeat its route decorator"):
        Child.as_urls()


def test_native_handler_requires_decorator() -> None:
    class Example(PydanticGroup):
        def post(self) -> str:
            return "native"

    with pytest.raises(RouteConfigurationError, match="explicit route decorator"):
        Example.as_urls()


def test_static_method_rejected() -> None:
    class Example(PydanticGroup):
        @staticmethod
        @get("")
        def action(instance: object) -> str:
            return ""

    with pytest.raises(RouteConfigurationError, match="instance methods"):
        Example.as_urls()


def test_wrong_decorator_order_reports_how_to_fix_it() -> None:
    class Example(PydanticGroup):
        @modify(tags=["wrong order"])
        @get("")
        def action(self) -> str:
            return ""

    with pytest.raises(RouteConfigurationError, match="above DMR decorators"):
        Example.as_urls()


def test_duplicate_inherited_pair_is_rejected() -> None:
    class Base(PydanticGroup):
        @get("")
        def first(self) -> str:
            return ""

    class Child(Base):
        @get("")
        def second(self) -> str:
            return ""

    with pytest.raises(RouteConfigurationError, match="Duplicate route"):
        Child.as_urls()


def test_sibling_mixin_cannot_silently_hide_a_route() -> None:
    class Left(PydanticGroup):
        def action(self) -> str:
            return "undecorated"

    class Right(PydanticGroup):
        @get("")
        def action(self) -> str:
            return "routed"

    class Example(Left, Right):  # pyright: ignore[reportIncompatibleVariableOverride]
        pass

    with pytest.raises(RouteConfigurationError, match="repeat its route decorator"):
        Example.as_urls()
