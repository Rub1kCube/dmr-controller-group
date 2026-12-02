from typing import ClassVar, TypeVar

import pytest
from dmr import Controller
from dmr.exceptions import UnsolvableAnnotationsError
from dmr.plugins.pydantic import PydanticSerializer
from dmr.serializer import BaseSerializer

from dmr_controller_group import ControllerGroup, get
from dmr_controller_group.exceptions import RouteConfigurationError
from tests.fixtures.controllers import PydanticGroup


_SerializerT = TypeVar("_SerializerT", bound=BaseSerializer)


def test_invalid_generic_serializer_is_validated_by_dmr() -> None:
    class Posts(ControllerGroup[str]):  # type: ignore[type-var]  # pyright: ignore[reportInvalidTypeArguments]
        @get("")
        def listing(self) -> str:
            return "ok"

    with pytest.raises(UnsolvableAnnotationsError):
        Posts.as_urls()


def test_unresolved_generic_serializer_is_rejected() -> None:
    class Posts(ControllerGroup[_SerializerT]):
        @get("")
        def listing(self) -> str:
            return "ok"

    with pytest.raises(UnsolvableAnnotationsError):
        Posts.as_urls()


def test_invalid_explicit_base_does_not_fall_back_to_generic() -> None:
    class Posts(ControllerGroup[PydanticSerializer]):
        base_controller_cls = str  # type: ignore[assignment]

        @get("")
        def listing(self) -> str:
            return "ok"

    with pytest.raises(RouteConfigurationError, match="base_controller_cls"):
        Posts.as_urls()


def test_base_controller_requires_a_concrete_serializer() -> None:
    class Example(PydanticGroup):
        base_controller_cls: ClassVar[type[Controller[BaseSerializer]] | None] = Controller

        @get("")
        def action(self) -> str:
            return "ok"

    with pytest.raises(UnsolvableAnnotationsError):
        Example.as_urls()
