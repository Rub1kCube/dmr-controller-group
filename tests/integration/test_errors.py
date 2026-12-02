from collections.abc import Sequence, Set as AbstractSet
from http import HTTPMethod, HTTPStatus
from typing import Any, ClassVar, override

import pytest
from django.http import HttpResponse
from django.test import Client
from dmr import Controller, ResponseSpec
from dmr.serializer import BaseSerializer
from dmr.types import EMPTY

from dmr_controller_group import get, post
from tests.fixtures.controllers import BaseController, PydanticGroup
from tests.types import MountControllerGroup


def test_inherited_error_handler_and_response_specs(client: Client, mount_group: MountControllerGroup) -> None:
    class Base(PydanticGroup):
        responses: ClassVar[Sequence[ResponseSpec] | EMPTY | None] = [
            ResponseSpec(str, status_code=HTTPStatus.BAD_REQUEST)
        ]

        @override
        def handle_error(self, endpoint: Any, controller: Any, exc: Exception) -> HttpResponse:
            return self.to_response(f"handled {exc}", status_code=HTTPStatus.BAD_REQUEST)

    class Example(Base):
        @get("first/")
        def first(self) -> str:
            raise ValueError("first")

        @get("second/")
        def second(self) -> str:
            raise ValueError("second")

    mount_group(Example)
    for path in ["first", "second"]:
        response = client.get(f"/api/{path}/")
        assert response.status_code == 400
        assert response.json() == f"handled {path}"


def test_group_error_handler_can_call_super_into_base_controller(
    client: Client, mount_group: MountControllerGroup
) -> None:
    class CustomBase(BaseController):
        is_abstract = True
        responses: ClassVar[Sequence[ResponseSpec] | EMPTY | None] = [
            ResponseSpec(str, status_code=HTTPStatus.BAD_REQUEST)
        ]

        @override
        def handle_error(self, endpoint: Any, controller: Any, exc: Exception) -> HttpResponse:
            return self.to_response(f"base: {exc}", status_code=HTTPStatus.BAD_REQUEST)

    class Example(PydanticGroup):
        base_controller_cls: ClassVar[type[Controller[BaseSerializer]] | None] = CustomBase

        @get("")
        def action(self) -> str:
            raise ValueError("original")

        @override
        def handle_error(self, endpoint: Any, controller: Any, exc: Exception) -> HttpResponse:
            return super().handle_error(endpoint, controller, LookupError(f"translated {exc}"))

    mount_group(Example)

    assert client.get("/api/").json() == "base: translated original"


@pytest.mark.parametrize("is_async", [False, True])
@pytest.mark.parametrize("overrides_base", [False, True], ids=["base-hook", "group-hook"])
def test_error_hook_priority(
    client: Client, mount_group: MountControllerGroup, is_async: bool, overrides_base: bool
) -> None:
    class CustomBase(BaseController):
        is_abstract = True
        responses: ClassVar[Sequence[ResponseSpec] | EMPTY | None] = [
            ResponseSpec(str, status_code=HTTPStatus.BAD_REQUEST)
        ]

        @override
        def handle_error(self, endpoint: Any, controller: Any, exc: Exception) -> HttpResponse:
            return self.to_response("base sync", status_code=HTTPStatus.BAD_REQUEST)

        @override
        async def handle_async_error(self, endpoint: Any, controller: Any, exc: Exception) -> HttpResponse:
            return self.to_response("base async", status_code=HTTPStatus.BAD_REQUEST)

    class Example(PydanticGroup):
        base_controller_cls: ClassVar[type[Controller[BaseSerializer]] | None] = CustomBase

        @get("sync/")
        def first(self) -> str:
            raise ValueError

        @get("async/")
        async def second(self) -> str:
            raise ValueError

    class Override(Example):
        @override
        def handle_error(self, endpoint: Any, controller: Any, exc: Exception) -> HttpResponse:
            return self.to_response("group sync", status_code=HTTPStatus.BAD_REQUEST)

        @override
        async def handle_async_error(self, endpoint: Any, controller: Any, exc: Exception) -> HttpResponse:
            return self.to_response("group async", status_code=HTTPStatus.BAD_REQUEST)

    mount_group(Override if overrides_base else Example)
    path = "async" if is_async else "sync"
    response = client.get(f"/api/{path}/")

    assert response.status_code == HTTPStatus.BAD_REQUEST
    assert response.json() == f"{'group' if overrides_base else 'base'} {path}"


@pytest.mark.parametrize("is_async", [False, True])
def test_error_hook_uses_compiled_controller_type_when_first_route_is_excluded(
    is_async: bool, client: Client, mount_group: MountControllerGroup
) -> None:
    class CustomBase(BaseController):
        is_abstract = True
        allowed_http_methods: ClassVar[AbstractSet[str]] = frozenset({HTTPMethod.GET.lower()})
        responses: ClassVar[Sequence[ResponseSpec] | EMPTY | None] = [
            ResponseSpec(str, status_code=HTTPStatus.BAD_REQUEST)
        ]

    class Example(PydanticGroup):
        base_controller_cls: ClassVar[type[Controller[BaseSerializer]] | None] = CustomBase

        if is_async:

            @post("")
            def excluded_sync(self) -> str:
                raise AssertionError("Excluded handler must not run")

            @get("")
            async def enabled_async(self) -> str:
                raise ValueError("async")

        else:

            @post("")
            async def excluded_async(self) -> str:
                raise AssertionError("Excluded handler must not run")

            @get("")
            def enabled_sync(self) -> str:
                raise ValueError("sync")

        @override
        def handle_error(self, endpoint: Any, controller: Any, exc: Exception) -> HttpResponse:
            return self.to_response(f"sync: {exc}", status_code=HTTPStatus.BAD_REQUEST)

        @override
        async def handle_async_error(self, endpoint: Any, controller: Any, exc: Exception) -> HttpResponse:
            return self.to_response(f"async: {exc}", status_code=HTTPStatus.BAD_REQUEST)

    mount_group(Example)
    response = client.get("/api/")

    assert response.status_code == 400
    assert response.json() == ("async: async" if is_async else "sync: sync")
    assert client.post("/api/").status_code == 405
