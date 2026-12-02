from typing import Any, ClassVar, cast

import pytest
from dmr import Controller
from dmr.exceptions import EndpointMetadataError
from dmr.options_mixins import MetaMixin
from dmr.plugins.pydantic import PydanticSerializer
from dmr.serializer import BaseSerializer

from dmr_controller_group import ControllerGroup, get, post
from dmr_controller_group.exceptions import RouteConfigurationError
from tests.fixtures.controllers import BaseController, PydanticGroup


def test_missing_serializer_and_base_controller() -> None:
    with pytest.raises(RouteConfigurationError, match="base_controller_cls"):
        ControllerGroup.as_urls()


def test_empty_group() -> None:
    class Empty(PydanticGroup):
        pass

    with pytest.raises(RouteConfigurationError, match="at least one route"):
        Empty.as_urls()

    assert not hasattr(ControllerGroup, "as_view")


def test_concrete_base_controller_is_rejected() -> None:
    class Concrete(Controller[PydanticSerializer]):
        def get(self) -> str:
            return "unexpected"

    class Example(PydanticGroup):
        base_controller_cls: ClassVar[type[Controller[BaseSerializer]] | None] = Concrete

        @get("")
        def action(self) -> str:
            return "ok"

    with pytest.raises(RouteConfigurationError, match="must be abstract"):
        Example.as_urls()


@pytest.mark.parametrize("base", [None, object, 42, str])
def test_invalid_base_controller(base: object) -> None:
    class Example(PydanticGroup):
        base_controller_cls: ClassVar[type[Controller[BaseSerializer]] | None] = cast("Any", base)

        @get("")
        def action(self) -> str:
            return "ok"

    with pytest.raises(RouteConfigurationError, match="base_controller_cls"):
        Example.as_urls()


def test_abstract_base_must_not_supply_business_http_handlers() -> None:
    class CustomBase(BaseController):
        is_abstract = True

        def post(self) -> str:
            return "must not appear on every route"

    class Example(PydanticGroup):
        base_controller_cls: ClassVar[type[Controller[BaseSerializer]] | None] = CustomBase

        @get("")
        def action(self) -> str:
            return "ok"

    with pytest.raises(RouteConfigurationError, match="no HTTP handlers"):
        Example.as_urls()


def test_meta_mixin_execution_type_is_validated_by_dmr() -> None:
    class CustomBase(MetaMixin, BaseController):
        is_abstract = True

    class Example(PydanticGroup):
        base_controller_cls: ClassVar[type[Controller[BaseSerializer]] | None] = CustomBase

        @get("")
        async def read(self) -> str:
            return "ok"

    with pytest.raises(EndpointMetadataError, match="mixed sync and async"):
        Example.as_urls()


def test_mixed_methods_on_one_path_rejected() -> None:
    class Example(PydanticGroup):
        @get("")
        def sync_action(self) -> str:
            return "sync"

        @post("")
        async def async_action(self) -> str:
            return "async"

    with pytest.raises(EndpointMetadataError, match="mixed sync and async"):
        Example.as_urls()
