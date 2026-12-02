from __future__ import annotations

from dataclasses import dataclass
from types import FunctionType
from typing import TYPE_CHECKING

from dmr import Controller

from dmr_controller_group.endpoints import AnyRoutedEndpoint, RoutedEndpoint
from dmr_controller_group.exceptions import RouteConfigurationError


if TYPE_CHECKING:
    from collections.abc import Iterator


_HTTP_METHOD_NAMES = Controller.allowed_http_methods | {"options"}


@dataclass(frozen=True, slots=True)
class RouteGroup:
    path: str
    name: str | None
    endpoints: tuple[AnyRoutedEndpoint, ...]


def collect_routes(group: type) -> list[RouteGroup]:
    """Compile group declarations into validated routes in declaration and MRO order."""
    paths: dict[str, list[AnyRoutedEndpoint]] = {}

    for endpoint in _iter_endpoints(group):
        paths.setdefault(endpoint.path, []).append(endpoint)

    return [_build_route_group(path, endpoints) for path, endpoints in paths.items()]


def _iter_endpoints(group: type) -> Iterator[AnyRoutedEndpoint]:
    """Yield effective route declarations without invoking descriptors."""
    routed_attributes = {
        attribute
        for base in group.__mro__
        for attribute, value in vars(base).items()
        if isinstance(value, RoutedEndpoint)
    }
    seen: set[str] = set()

    for base in group.__mro__:
        for attribute, value in vars(base).items():
            if attribute in seen:
                continue

            seen.add(attribute)
            label = f"{group.__qualname__}.{attribute}"

            if isinstance(value, (staticmethod, classmethod)) and isinstance(value.__func__, RoutedEndpoint):
                msg = f"{label}: routes require instance methods."
                raise RouteConfigurationError(msg)

            if isinstance(value, RoutedEndpoint):
                if hasattr(value, "__dmr_payload__"):
                    msg = f"{label}: place the route decorator above DMR decorators."
                    raise RouteConfigurationError(msg)
                yield value

            elif attribute in routed_attributes:
                msg = f"{label} overrides a routed method; repeat its route decorator."
                raise RouteConfigurationError(msg)

            elif attribute in _HTTP_METHOD_NAMES and isinstance(value, FunctionType):
                msg = f"{label} must have an explicit route decorator."
                raise RouteConfigurationError(msg)


def _build_route_group(path: str, endpoints: list[AnyRoutedEndpoint]) -> RouteGroup:
    """Require one handler per HTTP method and one URL name for an exact path."""
    methods: dict[str, AnyRoutedEndpoint] = {}
    names: set[str] = set()

    for endpoint in endpoints:
        if previous := methods.get(endpoint.method):
            msg = (
                f"Duplicate route {endpoint.method} {path!r}: "
                f"{previous.function.__qualname__} and {endpoint.function.__qualname__}."
            )
            raise RouteConfigurationError(msg)

        methods[endpoint.method] = endpoint

        if endpoint.name is not None:
            names.add(endpoint.name)

    if len(names) > 1:
        msg = f"Conflicting URL names for path {path!r}: {sorted(names)!r}."
        raise RouteConfigurationError(msg)

    return RouteGroup(path, next(iter(names), None), tuple(endpoints))
