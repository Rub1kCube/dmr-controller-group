# dmr-controller-group

<div align="left">

[![Modern REST](https://img.shields.io/badge/Modern%20REST-0C4B33?logo=data:image/svg+xml;base64,PHN2ZyB3aWR0aD0iMTA4MCIgaGVpZ2h0PSIxMDgwIiB2aWV3Qm94PSIwIDAgMTA4MCAxMDgwIiBmaWxsPSJub25lIiB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciPgo8cGF0aCBkPSJNMiA3MDQuMDJMMTQ1LjQ1OSA0NjYuMTlMMjc3Ljg4MyA3MDQuMDJMMTQ1LjQ1OSA5NDEuODQ5TDIgNzA0LjAyWiIgZmlsbD0id2hpdGUiLz4KPHBhdGggZD0iTTE0NS40NTkgOTQxLjg0OUwyIDcwNC4wMkgyNzcuODgzTDE0NS40NTkgOTQxLjg0OVoiIGZpbGw9IndoaXRlIi8+CjxwYXRoIGQ9Ik02NzguOTQ4IDcwNC4wMzVMMzQxLjIzIDEzOEwyMjcuMDcxIDMyOC4yNjRMNDM2LjM2MiA3MDQuMDM1TDMwMy4xNzcgOTQxLjg2NEg1MzYuMjVMNjc4Ljk0OCA3MDQuMDM1WiIgZmlsbD0id2hpdGUiLz4KPHBhdGggZD0iTTY3OC45MzcgNzA0LjAyNkg0MzYuMzVMMzAzLjE2NiA5NDEuODU2SDUzNi4yMzlMNjc4LjkzNyA3MDQuMDI2WiIgZmlsbD0id2hpdGUiLz4KPHBhdGggZD0iTTEwNzguMTcgNzA0LjAzNUw3NDAuNDUxIDEzOEw2MjYuMjkzIDMyOC4yNjRMODM1LjU4MyA3MDQuMDM1TDcwMi4zOTkgOTQxLjg2NEg5MzUuNDcyTDEwNzguMTcgNzA0LjAzNVoiIGZpbGw9IndoaXRlIi8+CjxwYXRoIGQ9Ik0xMDc4LjE3IDcwNC4wMzVIODM1LjU4M0w3MDIuMzk5IDk0MS44NjRIOTM1LjQ3MkwxMDc4LjE3IDcwNC4wMzVaIiBmaWxsPSJ3aGl0ZSIvPgo8L3N2Zz4K&color=35544A)](https://github.com/wemake-services/django-modern-rest)
[![Supported Python Version](https://img.shields.io/pypi/pyversions/django-modern-rest.svg)](https://pypi.org/project/django-modern-rest/)

</div>

An extension for [django-modern-rest](https://github.com/wemake-services/django-modern-rest)
that groups related endpoints in a single `ControllerGroup` class,
lets you name handlers freely, and defines HTTP methods and routes through decorators.

Calling `as_urls()` creates a separate `Controller` class for each unique path.
Handlers with the same path and different HTTP methods share a controller.
DMR's mechanisms remain unchanged: endpoint creation, validation, serialization,
authentication, throttling, dispatch, and OpenAPI generation are handled by DMR.
Handlers support standard DMR decorators: `modify`, `validate`, their `.lazy`
variants, and `endpoint_decorator`. Place the route decorator (`@get`, `@post`,
and others) above them. Use `base_controller_cls` to provide a custom abstract
`Controller` with shared settings, methods, and schema hooks.

Works for:
- CPython 3.11+
- Django >=5.0,<6.2
- django-modern-rest 0.17

## Installation

```bash
pip install dmr-controller-group
```

See the [installation guide](https://dmr-controller-group.readthedocs.io/en/latest/pages/installation.html) for uv and Poetry commands.

## Example

```python
import uuid
from http import HTTPStatus

from dmr import Body, Path, modify
from dmr.plugins.pydantic import PydanticSerializer
from dmr.routing import Router
from pydantic import BaseModel

from dmr_controller_group import ControllerGroup, delete, get, post


class NewPost(BaseModel):
    title: str


class PostUid(BaseModel):
    post_uid: uuid.UUID


class Posts(ControllerGroup[PydanticSerializer]):
    tags = ("Posts",)

    @get(name="posts")
    def listing(self) -> list[str]:
        return ["First post"]

    @post
    def create(self, parsed_body: Body[NewPost]) -> NewPost:
        return parsed_body

    @post("<uuid:post_uid>/approve/", name="post-approve")
    @modify(status_code=HTTPStatus.OK)
    def approve(self, parsed_path: Path[PostUid]) -> str:
        return f"Approved {parsed_path.post_uid}"

    @post("<uuid:post_uid>/reject/", name="post-reject")
    @modify(status_code=HTTPStatus.OK)
    def reject(self, parsed_path: Path[PostUid]) -> str:
        return f"Rejected {parsed_path.post_uid}"

    @delete("<uuid:post_uid>/")
    @modify(status_code=HTTPStatus.NO_CONTENT)
    def destroy(self, parsed_path: Path[PostUid]) -> None:
        return None


router = Router("api/posts/", Posts.as_urls())
urlpatterns = [router.to_urlpatterns()]
```

## Route decorators

The example above creates four controller classes: one with `get` and `post` for the empty path,
two with `post` for the approval and rejection paths, and one with `delete` for the object path.

The following route decorators are available:

- `@get` — declares a handler for `GET` requests.
- `@post` — declares a handler for `POST` requests.
- `@put` — declares a handler for `PUT` requests.
- `@patch` — declares a handler for `PATCH` requests.
- `@delete` — declares a handler for `DELETE` requests.

> [!TIP]
> All decorators default to `path=""`: you can write
> `@get()`, `@post()`, `@put()`, `@patch()`, and `@delete()`.
> With no arguments, parentheses are optional: `@get`, `@post`, `@put`, `@patch`,
> and `@delete` are equivalent to calls with an empty path. Use parentheses
> to pass `path` or `name`: `@get("details/")`, `@get(name="posts")`.

## Configuration and error handling

`ControllerGroup[Serializer]` uses the standard DMR `Controller`.
The serializer type parameter is inherited and can be specialized in subclasses.
A custom `base_controller_cls` takes priority and lets you omit the type parameter.
If neither a serializer nor a base controller is provided, `as_urls()` raises a configuration error.

> [!NOTE]
> You can override configurable `Controller` attributes directly on the group:
> `auth`, `throttling`, `parsers`, `renderers`, `responses`, `validate_responses`,
> `endpoint_cls`, OpenAPI settings, and others. They apply to every path in the group
> and take priority over values from `base_controller_cls`.

```python
from dmr import Controller
from dmr.plugins.pydantic import PydanticSerializer
from dmr.routing import Router

from dmr_controller_group import ControllerGroup, get


class ProjectController(Controller[PydanticSerializer]):
    is_abstract = True


class CustomPosts(ControllerGroup):
    base_controller_cls = ProjectController
    tags = ("Posts",)
    validate_responses = True

    @get(name="posts")
    def listing(self) -> list[str]:
        return ["First post"]


router = Router("api/posts/", CustomPosts.as_urls())
urlpatterns = [router.to_urlpatterns()]
```

`ProjectController` provides the DMR base and serializer, while `CustomPosts`
declares routes through `ControllerGroup`. The `base_controller_cls` attribute connects them.

> [!IMPORTANT]
> The base controller must be abstract, have a concrete serializer, and define no
> HTTP handlers. The `meta` method and DMR's OPTIONS mixins are allowed.

Generated controllers inherit from the group and the selected base controller,
including its settings, methods, and schema hooks. The group can define `handle_error`
(sync) and `handle_async_error` (async); otherwise, the base controller's hooks are used.
Declare custom base methods on the group for type checking when needed.
See [configuration and error handling](https://dmr-controller-group.readthedocs.io/en/latest/pages/configuration.html) for details.

## Routing and OpenAPI

Methods with route decorators can still be called through an instance and `super()`.
Paths are relative and use Django's `path()` syntax.

- Each path has one controller and one URL name; setting `name` on one handler is enough.
  Duplicate path and HTTP method pairs are not allowed.
- Routes declared on the group precede inherited routes, in declaration order.
  Repeat the route decorator when overriding a handler.
- `HEAD` and `OPTIONS` are not added automatically. Enable OPTIONS through the base controller.

> [!IMPORTANT]
> Handlers for the same path, including `meta`, must all use `def` or all use `async def`.
> A group can combine `def` and `async def` handlers for different paths.

Each `as_urls()` call creates independent controllers and URL patterns with stable class names.
See the [routing rules](https://dmr-controller-group.readthedocs.io/en/latest/pages/routing.html) for details.

## Documentation

[Full documentation](https://dmr-controller-group.readthedocs.io/en/latest/)

## License
[MIT](LICENSE)
