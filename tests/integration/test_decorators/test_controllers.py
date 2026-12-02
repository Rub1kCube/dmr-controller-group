from collections.abc import Callable, Sequence
from http import HTTPStatus
from typing import Any, ClassVar

from django.http import HttpRequest, HttpResponse
from django.test import Client
from django.views.decorators.cache import never_cache
from dmr import HeaderSpec, ResponseSpec, modify
from dmr.decorators import dispatch_decorator, wrap_middleware
from dmr.openapi import build_schema
from dmr.plugins.pydantic import PydanticSerializer

from dmr_controller_group import ControllerGroup, get
from dmr_controller_group.groups import ControllerDecorator
from tests.fixtures.controllers import PydanticGroup
from tests.types import MountControllerGroup


def test_dispatch_decorator_applies_to_every_generated_controller(
    client: Client, mount_group: MountControllerGroup
) -> None:
    class Example(ControllerGroup[PydanticSerializer]):
        controller_decorators: ClassVar[Sequence[ControllerDecorator]] = (dispatch_decorator(never_cache),)

        @get("sync/")
        def first(self) -> str:
            return "sync"

        @get("async/")
        async def second(self) -> str:
            return "async"

    mount_group(Example)
    for path in ("sync", "async"):
        response = client.get(f"/api/{path}/")
        assert response.json() == path
        assert "no-store" in response["Cache-Control"]
        rejected = client.post(f"/api/{path}/")
        assert rejected.status_code == HTTPStatus.METHOD_NOT_ALLOWED
        assert "no-store" in rejected["Cache-Control"]


def test_middleware_decorator_selects_sync_and_async_per_controller(
    client: Client, mount_group: MountControllerGroup
) -> None:
    def middleware(view: Callable[..., Any]) -> Callable[..., Any]:
        def wrapped(request: HttpRequest, *args: Any, **kwargs: Any) -> Any:
            if request.GET.get("stop"):
                return HttpResponse(status=HTTPStatus.NO_CONTENT, content_type="application/json")
            return view(request, *args, **kwargs)

        return wrapped

    def convert(response: HttpResponse) -> HttpResponse:
        response["X-Converted"] = "yes"
        return response

    decorated = wrap_middleware(
        middleware,
        ResponseSpec(None, status_code=HTTPStatus.NO_CONTENT, headers={"X-Converted": HeaderSpec()}),
    )(convert)

    class Example(PydanticGroup):
        controller_decorators: ClassVar[Sequence[ControllerDecorator]] = (decorated,)

        @get("sync/")
        @modify(extra_responses=decorated.responses)
        def first(self) -> str:
            return "sync"

        @get("async/")
        @modify(extra_responses=decorated.responses)
        async def second(self) -> str:
            return "async"

    router = mount_group(Example)
    for path in ("sync", "async"):
        assert client.get(f"/api/{path}/").json() == path
        stopped = client.get(f"/api/{path}/?stop=1")
        assert stopped.status_code == 204, stopped.content
        assert stopped["X-Converted"] == "yes"
        assert client.post(f"/api/{path}/").status_code == 405
    schema = build_schema(router)

    assert schema.paths is not None
    for path in ("sync", "async"):
        operation = schema.paths[f"/api/{path}/"].get
        assert operation is not None
        assert operation.responses is not None
        assert "204" in operation.responses
