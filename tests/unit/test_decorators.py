from collections.abc import Callable, Sequence
from http import HTTPMethod
from typing import Any, ClassVar, cast

import pytest

from dmr_controller_group import delete, get, patch, post, put
from dmr_controller_group.endpoints import RoutedEndpoint
from dmr_controller_group.exceptions import RouteConfigurationError
from dmr_controller_group.groups import ControllerDecorator
from tests.fixtures.controllers import PydanticGroup


@pytest.mark.parametrize("path", [None, 123, "/absolute/"])
def test_invalid_paths(path: object) -> None:
    with pytest.raises(RouteConfigurationError):
        get(cast("Any", path))(lambda self: "")


@pytest.mark.parametrize("name", ["", 123])
def test_invalid_names(name: object) -> None:
    with pytest.raises(RouteConfigurationError, match="URL name"):
        get("", name=cast("Any", name))(lambda self: "")


@pytest.mark.parametrize(
    ("decorator", "method"),
    [
        (get, HTTPMethod.GET),
        (post, HTTPMethod.POST),
        (put, HTTPMethod.PUT),
        (patch, HTTPMethod.PATCH),
        (delete, HTTPMethod.DELETE),
    ],
    ids=["get", "post", "put", "patch", "delete"],
)
def test_route_metadata(decorator: Callable[..., Any], method: HTTPMethod) -> None:
    def action(self: object) -> str:
        return "ok"

    endpoint = decorator("details/", name="detail")(action)

    assert isinstance(endpoint, RoutedEndpoint)
    assert endpoint.function is action
    assert endpoint.method == method
    assert endpoint.path == "details/"
    assert endpoint.name == "detail"


@pytest.mark.parametrize("style", ["bare", "empty", "explicit", "named"])
def test_decorator_forms(style: str) -> None:
    def action(self: object) -> str:
        return "ok"

    decorators: dict[str, Callable[..., Any]] = {
        "bare": get,
        "empty": get(),
        "explicit": get(""),
        "named": get(name="root"),
    }
    endpoint = decorators[style](action)

    assert endpoint.function is action
    assert endpoint.method == HTTPMethod.GET
    assert endpoint.path == ""
    assert endpoint.name == ("root" if style == "named" else None)


def test_stacked_route_decorators_are_rejected() -> None:
    with pytest.raises(RouteConfigurationError, match="cannot be stacked"):

        class Example(PydanticGroup):
            @get("first/")
            @post("second/")
            def action(self) -> str:
                return "ok"


def test_controller_decorators_use_python_decorator_order() -> None:
    calls: list[str] = []

    def outer(cls: type[Any]) -> type[Any]:
        calls.append("outer")
        return cls

    def inner(cls: type[Any]) -> type[Any]:
        calls.append("inner")
        return cls

    class Example(PydanticGroup):
        controller_decorators: ClassVar[Sequence[ControllerDecorator]] = (outer, inner)

        @get("")
        def action(self) -> str:
            return "ok"

    Example.as_urls()

    assert calls == ["inner", "outer"]
