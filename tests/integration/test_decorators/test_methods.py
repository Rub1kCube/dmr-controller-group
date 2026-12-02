from collections.abc import Callable
from functools import wraps
from http import HTTPStatus
from typing import Any, ClassVar, override

from django.http import HttpRequest, HttpResponse
from django.test import Client
from dmr import Controller, ResponseSpec, modify, validate
from dmr.decorators import endpoint_decorator
from dmr.endpoint import Endpoint, ModifyAnyCallable, ValidateAnyCallable
from dmr.openapi import build_schema
from dmr.serializer import BaseSerializer

from dmr_controller_group import get
from tests.fixtures.controllers import BaseController, PydanticGroup
from tests.helpers import view_class
from tests.types import MountControllerGroup


def test_validate_lazy_receives_the_generated_controller(client: Client, mount_group: MountControllerGroup) -> None:
    received: list[type] = []

    class Example(PydanticGroup):
        @classmethod
        def specification(cls) -> ValidateAnyCallable:
            received.append(cls)
            return validate(ResponseSpec(str, status_code=HTTPStatus.OK))

        @get("")
        @validate.lazy(specification)
        def action(self) -> HttpResponse:
            return self.to_response("validated")

    router = mount_group(Example)

    assert received == [view_class(router.urls[0])]
    assert client.get("/api/").json() == "validated"


def test_endpoint_decorator_preserves_wrappers_and_metadata(client: Client, mount_group: MountControllerGroup) -> None:
    calls: list[str] = []

    def observe(function: Callable[..., Any]) -> Callable[..., Any]:
        @wraps(function)
        def wrapped(request: HttpRequest, *args: Any, **kwargs: Any) -> Any:
            calls.append(request.path)
            return function(request, *args, **kwargs)

        return wrapped

    class Example(PydanticGroup):
        @get("sync/")
        @endpoint_decorator(observe)
        @modify(tags=["wrapped"])
        def action(self) -> str:
            return "ok"

        @get("async/")
        @endpoint_decorator(observe)
        async def async_action(self) -> str:
            return "async"

    router = mount_group(Example)

    assert client.get("/api/sync/").json() == "ok"
    assert client.get("/api/async/").json() == "async"
    assert calls == ["/api/sync/", "/api/async/"]
    schema = build_schema(router)

    assert schema.paths is not None
    operation = schema.paths["/api/sync/"].get

    assert operation is not None
    assert operation.tags == ["wrapped"]


def test_validate_and_original_method_calls(client: Client, mount_group: MountControllerGroup) -> None:
    class Example(PydanticGroup):
        @get("")
        @validate(ResponseSpec(str, status_code=HTTPStatus.OK))
        def action(self) -> HttpResponse:
            return self.to_response(self.helper())

        def helper(self) -> str:
            return "validated"

    mount_group(Example)

    assert client.get("/api/").json() == "validated"


def test_custom_endpoint_and_lazy_payload(client: Client, mount_group: MountControllerGroup) -> None:
    built: list[type[Controller[BaseSerializer]]] = []
    built_endpoints: list[Endpoint] = []

    class CustomEndpoint(Endpoint):
        @override
        def __init__(self, func: Callable[..., Any], *, controller_cls: Any) -> None:
            built.append(controller_cls)
            super().__init__(func, controller_cls=controller_cls)
            built_endpoints.append(self)

    class Example(PydanticGroup):
        endpoint_cls: ClassVar[type[Endpoint]] = CustomEndpoint
        label = "custom"

        @classmethod
        def specification(cls) -> ModifyAnyCallable:
            assert issubclass(cls, Example)
            return modify(tags=[cls.label])

        @get("")
        @modify.lazy(specification)
        def action(self) -> str:
            return self.label

    mount_group(Example)

    assert client.get("/api/").json() == "custom"
    assert len(built) == 1
    assert Example in built[0].__mro__
    assert BaseController in built[0].__mro__
    assert built_endpoints[0].metadata.tags == ["custom"]
