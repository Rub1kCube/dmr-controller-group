from __future__ import annotations

from types import GenericAlias
from typing import TYPE_CHECKING, Any, ClassVar, Generic, Protocol, TypeVar, cast

from dmr import Controller
from dmr.routing import path
from dmr.serializer import BaseSerializer
from dmr.types import infer_annotation, safe_typevar

from dmr_controller_group._controllers import build_controller, validate_base_controller
from dmr_controller_group._routes import collect_routes
from dmr_controller_group.exceptions import RouteConfigurationError


if TYPE_CHECKING:
    from collections.abc import Mapping, Sequence, Set as AbstractSet
    from http import HTTPStatus

    from django.http import HttpRequest, HttpResponse
    from django.urls import URLPattern
    from django_stubs_ext import StrOrPromise
    from dmr.cookies import NewCookie
    from dmr.endpoint import Endpoint
    from dmr.errors import ErrorType
    from dmr.metadata import ResponseSpec
    from dmr.openapi.objects import Callback, ExternalDocumentation, Reference, SecurityRequirement, Server
    from dmr.renderers import Renderer
    from dmr.types import EMPTY


_ControllerT = TypeVar("_ControllerT", bound=Controller[BaseSerializer])
_SerializerT_co = TypeVar("_SerializerT_co", bound=BaseSerializer, covariant=True, default=BaseSerializer)


class ControllerDecorator(Protocol):
    """A decorator applied to each completed DMR controller."""

    def __call__(self, controller: type[_ControllerT], /) -> type[_ControllerT]: ...


class ControllerGroup(Generic[_SerializerT_co]):
    """Declare related routes compiled into ordinary DMR controllers per path."""

    base_controller_cls: ClassVar[type[Controller[BaseSerializer]] | None] = None
    controller_decorators: ClassVar[Sequence[ControllerDecorator]] = ()

    @classmethod
    def as_urls(cls) -> list[URLPattern]:
        """Build independent controllers and URL patterns in declaration order."""
        base_controller_cls = cls.base_controller_cls

        if base_controller_cls is None:
            serializer = infer_annotation(safe_typevar("_SerializerT_co"), cls)
            if serializer is BaseSerializer:
                msg = f"{cls.__qualname__} requires ControllerGroup[Serializer] or base_controller_cls."
                raise RouteConfigurationError(msg)

            # Default to the standard Controller base with the group's serializer.
            base_controller_cls = cast("type[Controller[BaseSerializer]]", GenericAlias(Controller, serializer))
        else:
            validate_base_controller(cls, base_controller_cls)

        routes = collect_routes(cls)

        if not routes:
            msg = f"{cls.__qualname__} requires at least one route."
            raise RouteConfigurationError(msg)

        return [
            path(route.path, build_controller(cls, base_controller_cls, route).as_view(), name=route.name)
            for route in routes
        ]

    # These members are supplied by the DMR base on generated instances.
    # No runtime stubs: they would mask the actual DMR implementations in the MRO.
    if TYPE_CHECKING:
        summary: ClassVar[StrOrPromise | EMPTY | None]
        description: ClassVar[StrOrPromise | EMPTY | None]
        tags: ClassVar[Sequence[str] | EMPTY | None]
        servers: ClassVar[Sequence[Server] | EMPTY | None]
        security: ClassVar[Sequence[SecurityRequirement] | EMPTY | None]
        deprecated: ClassVar[bool | EMPTY]
        external_docs: ClassVar[ExternalDocumentation | EMPTY | None]
        callbacks: ClassVar[Mapping[str, Callback | Reference] | EMPTY | None]
        x_extensions: ClassVar[Mapping[str, Any] | None]
        ignore_from_spec: ClassVar[bool]

        endpoint_cls: ClassVar[type[Endpoint]]
        responses: ClassVar[Sequence[ResponseSpec] | EMPTY | None]
        semantic_schema: ClassVar[bool | EMPTY]
        semantic_responses: ClassVar[bool | EMPTY]
        exclude_semantic_responses: ClassVar[AbstractSet[HTTPStatus] | EMPTY | None]
        semantic_auth: bool | EMPTY
        exclude_semantic_auth: AbstractSet[str] | EMPTY | None

        request: HttpRequest
        args: tuple[Any, ...]
        kwargs: dict[str, Any]
        api_endpoints: ClassVar[Mapping[str, Endpoint]]
        is_async: ClassVar[bool | None]

        def to_response(
            self,
            raw_data: Any,
            *,
            status_code: HTTPStatus | None = None,
            headers: Mapping[str, str] | None = None,
            cookies: Mapping[str, NewCookie] | None = None,
            renderer: Renderer | None = None,
        ) -> HttpResponse: ...

        def to_error(
            self,
            raw_data: Any,
            *,
            status_code: HTTPStatus,
            headers: Mapping[str, str] | None = None,
            cookies: Mapping[str, NewCookie] | None = None,
            renderer: Renderer | None = None,
        ) -> HttpResponse: ...

        def format_error(
            self,
            error: str | Exception,
            *,
            loc: str | list[str | int] | None = None,
            error_type: str | ErrorType | None = None,
        ) -> Any: ...

        def handle_error(
            self, endpoint: Endpoint, controller: Controller[BaseSerializer], exc: Exception
        ) -> HttpResponse: ...

        async def handle_async_error(
            self, endpoint: Endpoint, controller: Controller[BaseSerializer], exc: Exception
        ) -> HttpResponse: ...
