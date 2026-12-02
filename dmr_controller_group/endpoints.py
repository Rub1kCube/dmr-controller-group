from __future__ import annotations

import inspect
from functools import cached_property
from types import FunctionType, MethodType
from typing import TYPE_CHECKING, Any, Concatenate, Generic, ParamSpec, Self, TypeVar, cast, overload

from dmr_controller_group.exceptions import RouteConfigurationError


if TYPE_CHECKING:
    from collections.abc import Callable


_Params = ParamSpec("_Params")
_ReturnT_co = TypeVar("_ReturnT_co", covariant=True)


class RoutedEndpoint(Generic[_Params, _ReturnT_co]):
    """An endpoint declaration that binds like the original instance method."""

    def __init__(
        self,
        function: Callable[Concatenate[Any, _Params], _ReturnT_co],
        *,
        method: str,
        path: str,
        name: str | None,
    ) -> None:
        if not isinstance(path, str) or path.startswith("/"):  # type: ignore[redundant-expr]
            msg = "Route paths must be relative strings using Django path() syntax."
            raise RouteConfigurationError(msg)

        if name is not None and (not isinstance(name, str) or not name):  # type: ignore[redundant-expr]
            msg = "A URL name must be a nonempty string or None."
            raise RouteConfigurationError(msg)

        self.function = function
        self.method = method
        self.path = path
        self.name = name
        self.owner: type | None = None
        self.attribute: str | None = None

    @cached_property
    def is_async(self) -> bool:
        """Whether the declared handler is a coroutine function."""
        return inspect.iscoroutinefunction(self.function)

    def __set_name__(self, owner: type, name: str) -> None:
        self.owner = owner
        self.attribute = name

    @overload
    def __get__(self, instance: None, owner: type | None = None) -> Self: ...

    @overload
    def __get__(self, instance: object, owner: type | None = None) -> Callable[_Params, _ReturnT_co]: ...

    def __get__(self, instance: object | None, owner: type | None = None) -> Self | Callable[_Params, _ReturnT_co]:
        if instance is None:
            return self
        return cast("Callable[_Params, _ReturnT_co]", MethodType(self.function, instance))

    def __call__(self, instance: object, /, *args: _Params.args, **kwargs: _Params.kwargs) -> _ReturnT_co:
        return self.function(instance, *args, **kwargs)

    def as_method(self) -> FunctionType:
        """Clone the handler under its HTTP name, isolating DMR's mutations."""
        original = self.function

        clone = FunctionType(
            original.__code__, original.__globals__, self.method.lower(), original.__defaults__, original.__closure__
        )
        clone.__kwdefaults__ = None if original.__kwdefaults__ is None else original.__kwdefaults__.copy()
        clone.__module__ = original.__module__
        clone.__qualname__ = original.__qualname__
        clone.__doc__ = original.__doc__
        clone.__type_params__ = original.__type_params__
        clone.__annotate__ = original.__annotate__
        if original.__annotate__ is None:
            clone.__annotations__ = original.__annotations__.copy()
        clone.__dict__.update(original.__dict__)
        return clone


AnyRoutedEndpoint = RoutedEndpoint[..., Any]
