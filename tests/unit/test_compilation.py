from http import HTTPMethod, HTTPStatus
from typing import Any, ClassVar, override

from dmr import Body, Controller, modify
from dmr.openapi import build_schema
from dmr.plugins.pydantic import PydanticSerializer
from dmr.routing import Router
from dmr.serializer import BaseSerializer
from dmr.validation.controller import ControllerValidator

from dmr_controller_group import ControllerGroup, get, post
from tests.fixtures.controllers import BaseController, PydanticGroup
from tests.fixtures.models import CreateBody
from tests.helpers import view_class


def test_controllers_are_created_per_path_at_url_compilation() -> None:
    created: list[type] = []

    class CustomBase(BaseController):
        is_abstract = True

        @override
        def __init_subclass__(cls) -> None:
            super().__init_subclass__()
            created.append(cls)

    class Example(PydanticGroup):
        base_controller_cls: ClassVar[type[Controller[BaseSerializer]] | None] = CustomBase

        @get("first/")
        def first(self) -> str:
            return "first"

        @post("first/")
        def create(self) -> str:
            return "created"

        @get("second/")
        def second(self) -> str:
            return "second"

    assert created == []
    first, second = Example.as_urls()
    first_cls = view_class(first)
    second_cls = view_class(second)

    assert first_cls is not second_cls
    assert Example in first_cls.__mro__
    assert CustomBase in first_cls.__mro__
    assert set(first_cls.api_endpoints) == {HTTPMethod.GET, HTTPMethod.POST}
    assert set(second_cls.api_endpoints) == {HTTPMethod.GET}
    assert not first_cls.is_abstract
    assert first_cls.is_async is False
    assert created == [first_cls, second_cls]
    assert not issubclass(Example, Controller)
    assert not hasattr(Example, "api_endpoints")
    rebuilt = Example.as_urls()

    assert len(created) == 4
    assert view_class(rebuilt[0]) is not first_cls
    assert view_class(rebuilt[0]).__qualname__ == first_cls.__qualname__


def test_generic_serializer_without_custom_base() -> None:
    class Posts(ControllerGroup[PydanticSerializer]):
        @get("")
        def listing(self) -> list[str]:
            return ["first"]

        @post("")
        def create(self, parsed_body: Body[CreateBody]) -> CreateBody:
            return parsed_body

        @get("async/")
        @modify(status_code=HTTPStatus.ACCEPTED)
        async def approve(self) -> str:
            return "accepted"

    patterns = Posts.as_urls()

    assert Posts.base_controller_cls is None
    assert not issubclass(Posts, Controller)
    assert len(patterns) == 2
    for pattern in patterns:
        assert view_class(pattern).serializer is PydanticSerializer
    sync_controller, async_controller = map(view_class, patterns)

    assert sync_controller.is_async is False
    assert set(sync_controller.api_endpoints) == {HTTPMethod.GET, HTTPMethod.POST}
    assert async_controller.is_async is True
    assert HTTPStatus.ACCEPTED in async_controller.api_endpoints[HTTPMethod.GET].metadata.responses


def test_standard_dmr_validation_and_schema_hooks_run_per_controller() -> None:
    validated: list[tuple[bool | None, set[str]]] = []
    documented: list[tuple[bool | None, set[str]]] = []

    class CustomValidator(ControllerValidator):
        @override
        def __call__(self, controller: type[Controller[BaseSerializer]]) -> bool | None:
            is_async = super().__call__(controller)
            if not controller.is_abstract:
                validated.append((is_async, set(controller.api_endpoints)))
            return is_async

    class CustomBase(BaseController):
        is_abstract = True
        controller_validator_cls: ClassVar[type[ControllerValidator]] = CustomValidator

        @classmethod
        @override
        def get_schema(cls, route_metadata: Any, context: Any, router: Router) -> Any:
            assert issubclass(cls, Example)
            documented.append((cls.is_async, set(cls.api_endpoints)))
            return super().get_schema(route_metadata, context, router)

    class Example(PydanticGroup):
        base_controller_cls: ClassVar[type[Controller[BaseSerializer]] | None] = CustomBase

        @get("sync/")
        def sync_action(self) -> str:
            return "sync"

        @get("async/")
        async def async_action(self) -> str:
            return "async"

    router = Router("api/", Example.as_urls())
    schema = build_schema(router)

    assert schema.paths is not None
    assert set(schema.paths) == {"/api/sync/", "/api/async/"}
    assert validated == documented == [(False, {HTTPMethod.GET}), (True, {HTTPMethod.GET})]
    assert not hasattr(Example, "api_endpoints")
