from collections.abc import Callable
from http import HTTPMethod
from types import FunctionType
from typing import Any, Concatenate, ParamSpec, TypeVar, overload

from dmr_controller_group.endpoints import RoutedEndpoint
from dmr_controller_group.exceptions import RouteConfigurationError


_Params = ParamSpec("_Params")
_ReturnT = TypeVar("_ReturnT")


def _route(
    method: str,
    path: str | Callable[Concatenate[Any, _Params], _ReturnT],
    *,
    name: str | None,
) -> (
    RoutedEndpoint[_Params, _ReturnT]
    | Callable[[Callable[Concatenate[Any, _Params], _ReturnT]], RoutedEndpoint[_Params, _ReturnT]]
):
    route_path = "" if callable(path) else path

    def decorate(
        function: Callable[Concatenate[Any, _Params], _ReturnT],
    ) -> RoutedEndpoint[_Params, _ReturnT]:
        if not isinstance(function, FunctionType):
            msg = "Route decorators require instance methods and cannot be stacked."
            raise RouteConfigurationError(msg)
        return RoutedEndpoint(function, method=method, path=route_path, name=name)

    return decorate(path) if callable(path) else decorate


@overload
def get(
    path: Callable[Concatenate[Any, _Params], _ReturnT],
    *,
    name: str | None = None,
) -> RoutedEndpoint[_Params, _ReturnT]: ...


@overload
def get(
    path: str = "",
    *,
    name: str | None = None,
) -> Callable[[Callable[Concatenate[Any, _Params], _ReturnT]], RoutedEndpoint[_Params, _ReturnT]]: ...


def get(
    path: str | Callable[Concatenate[Any, _Params], _ReturnT] = "",
    *,
    name: str | None = None,
) -> (
    RoutedEndpoint[_Params, _ReturnT]
    | Callable[[Callable[Concatenate[Any, _Params], _ReturnT]], RoutedEndpoint[_Params, _ReturnT]]
):
    """Declare a GET endpoint, above DMR's method decorators."""
    return _route(HTTPMethod.GET, path, name=name)


@overload
def post(
    path: Callable[Concatenate[Any, _Params], _ReturnT],
    *,
    name: str | None = None,
) -> RoutedEndpoint[_Params, _ReturnT]: ...


@overload
def post(
    path: str = "",
    *,
    name: str | None = None,
) -> Callable[[Callable[Concatenate[Any, _Params], _ReturnT]], RoutedEndpoint[_Params, _ReturnT]]: ...


def post(
    path: str | Callable[Concatenate[Any, _Params], _ReturnT] = "",
    *,
    name: str | None = None,
) -> (
    RoutedEndpoint[_Params, _ReturnT]
    | Callable[[Callable[Concatenate[Any, _Params], _ReturnT]], RoutedEndpoint[_Params, _ReturnT]]
):
    """Declare a POST endpoint, above DMR's method decorators."""
    return _route(HTTPMethod.POST, path, name=name)


@overload
def put(
    path: Callable[Concatenate[Any, _Params], _ReturnT],
    *,
    name: str | None = None,
) -> RoutedEndpoint[_Params, _ReturnT]: ...


@overload
def put(
    path: str = "",
    *,
    name: str | None = None,
) -> Callable[[Callable[Concatenate[Any, _Params], _ReturnT]], RoutedEndpoint[_Params, _ReturnT]]: ...


def put(
    path: str | Callable[Concatenate[Any, _Params], _ReturnT] = "",
    *,
    name: str | None = None,
) -> (
    RoutedEndpoint[_Params, _ReturnT]
    | Callable[[Callable[Concatenate[Any, _Params], _ReturnT]], RoutedEndpoint[_Params, _ReturnT]]
):
    """Declare a PUT endpoint, above DMR's method decorators."""
    return _route(HTTPMethod.PUT, path, name=name)


@overload
def patch(
    path: Callable[Concatenate[Any, _Params], _ReturnT],
    *,
    name: str | None = None,
) -> RoutedEndpoint[_Params, _ReturnT]: ...


@overload
def patch(
    path: str = "",
    *,
    name: str | None = None,
) -> Callable[[Callable[Concatenate[Any, _Params], _ReturnT]], RoutedEndpoint[_Params, _ReturnT]]: ...


def patch(
    path: str | Callable[Concatenate[Any, _Params], _ReturnT] = "",
    *,
    name: str | None = None,
) -> (
    RoutedEndpoint[_Params, _ReturnT]
    | Callable[[Callable[Concatenate[Any, _Params], _ReturnT]], RoutedEndpoint[_Params, _ReturnT]]
):
    """Declare a PATCH endpoint, above DMR's method decorators."""
    return _route(HTTPMethod.PATCH, path, name=name)


@overload
def delete(
    path: Callable[Concatenate[Any, _Params], _ReturnT],
    *,
    name: str | None = None,
) -> RoutedEndpoint[_Params, _ReturnT]: ...


@overload
def delete(
    path: str = "",
    *,
    name: str | None = None,
) -> Callable[[Callable[Concatenate[Any, _Params], _ReturnT]], RoutedEndpoint[_Params, _ReturnT]]: ...


def delete(
    path: str | Callable[Concatenate[Any, _Params], _ReturnT] = "",
    *,
    name: str | None = None,
) -> (
    RoutedEndpoint[_Params, _ReturnT]
    | Callable[[Callable[Concatenate[Any, _Params], _ReturnT]], RoutedEndpoint[_Params, _ReturnT]]
):
    """Declare a DELETE endpoint, above DMR's method decorators."""
    return _route(HTTPMethod.DELETE, path, name=name)
