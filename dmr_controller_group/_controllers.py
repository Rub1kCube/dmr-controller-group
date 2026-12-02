from __future__ import annotations

import inspect
from types import new_class
from typing import TYPE_CHECKING, Any, cast

from dmr import Controller
from dmr.decorators import dispatch_decorator
from dmr.types import is_safe_subclass

from dmr_controller_group.endpoints import RoutedEndpoint
from dmr_controller_group.exceptions import RouteConfigurationError


if TYPE_CHECKING:
    from dmr.serializer import BaseSerializer

    from dmr_controller_group._routes import RouteGroup
    from dmr_controller_group.groups import ControllerGroup


def has_http_handlers(
    controller_cls: type[Controller[BaseSerializer]],
) -> bool:
    return any(
        callable(getattr(controller_cls, method, None))
        for method in controller_cls.allowed_http_methods
        if method != "meta"
    )


def validate_base_controller(group: type[ControllerGroup[Any]], base_controller_cls: type[Controller[Any]]) -> None:
    """Validate that a custom base is an abstract DMR controller without HTTP handlers."""
    if not is_safe_subclass(base_controller_cls, Controller):
        msg = f"{group.__qualname__}.base_controller_cls must be a DMR Controller subclass."  # type: ignore[unreachable]
        raise RouteConfigurationError(msg)

    if not base_controller_cls.is_abstract or has_http_handlers(base_controller_cls):
        msg = f"{base_controller_cls.__qualname__} must be abstract and have no HTTP handlers (except meta)."
        raise RouteConfigurationError(msg)


def build_controller(
    group: type[ControllerGroup],
    base_controller_cls: type[Controller[BaseSerializer]],
    routes: RouteGroup,
) -> type[Controller[BaseSerializer]]:
    """Create a concrete controller; DMR builds and validates its endpoints."""
    methods: dict[str, Any] = {endpoint.method.lower(): endpoint.as_method() for endpoint in routes.endpoints}

    # A descriptor named `get` or `post` must not leak into unrelated paths.
    for method in base_controller_cls.allowed_http_methods:
        if method not in methods and isinstance(getattr(group, method, None), RoutedEndpoint):
            methods[method] = None

    name = f"{group.__name__}Controller"
    controller = cast(
        "type[Controller[BaseSerializer]]",
        new_class(
            name,
            (group, base_controller_cls),
            exec_body=lambda namespace: namespace.update(
                {
                    **methods,
                    "__module__": group.__module__,
                    "__qualname__": f"{group.__qualname__}Controller",
                    "__doc__": group.__doc__,
                    "is_abstract": False,
                }
            ),
        ),
    )

    if group.controller_decorators and controller.is_async and not inspect.iscoroutinefunction(controller.dispatch):
        controller = dispatch_decorator(inspect.markcoroutinefunction)(controller)

    for decorator in reversed(group.controller_decorators):
        controller = decorator(controller)
    return controller
