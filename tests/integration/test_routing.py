from collections.abc import Callable
from http import HTTPMethod, HTTPStatus
from typing import Any

import pytest
from django.test import Client
from django.urls import reverse
from dmr import Body, Path, modify
from dmr.routing import Router

from dmr_controller_group import ControllerGroup, delete, get, patch, post, put
from tests.fixtures.controllers import PydanticGroup
from tests.fixtures.models import CreateBody, PostId
from tests.types import MountControllerGroup


@pytest.fixture
def posts_group() -> type[ControllerGroup]:
    class Posts(PydanticGroup):
        @get(name="posts")
        def list_posts(self) -> list[str]:
            return ["first"]

        @post
        @modify(status_code=HTTPStatus.CREATED)
        def create(self, parsed_body: Body[CreateBody]) -> CreateBody:
            return parsed_body

        @post("<int:post_id>/approve/", name="post-approve")
        def approve(self, parsed_path: Path[PostId]) -> int:
            return parsed_path.post_id

        @post("<int:post_id>/reject/")
        def reject(self, parsed_path: Path[PostId]) -> str:
            return f"rejected {parsed_path.post_id}"

    return Posts


@pytest.fixture
def posts_router(mount_group: MountControllerGroup, posts_group: type[ControllerGroup]) -> Router:
    return mount_group(posts_group)


@pytest.mark.usefixtures("posts_router")
def test_shared_path_dispatches_get_and_post(client: Client) -> None:
    listing = client.get("/api/")
    created = client.post("/api/", {"title": "hello"}, content_type="application/json")

    assert listing.status_code == HTTPStatus.OK
    assert listing.json() == ["first"]
    assert created.status_code == HTTPStatus.CREATED
    assert created.json() == {"title": "hello"}


@pytest.mark.usefixtures("posts_router")
@pytest.mark.parametrize(
    ("action", "expected"),
    [("approve", 12), ("reject", "rejected 12")],
    ids=["approve", "reject"],
)
def test_action_paths(client: Client, action: str, expected: int | str) -> None:
    response = client.post(f"/api/12/{action}/")

    assert response.status_code == HTTPStatus.CREATED
    assert response.json() == expected


def test_url_names(posts_router: Router) -> None:
    assert reverse("posts") == "/api/"
    assert reverse("post-approve", kwargs={"post_id": 12}) == "/api/12/approve/"


@pytest.mark.parametrize(
    ("decorator", "method", "status_code"),
    [
        (get, HTTPMethod.GET, HTTPStatus.OK),
        (post, HTTPMethod.POST, HTTPStatus.CREATED),
        (put, HTTPMethod.PUT, HTTPStatus.OK),
        (patch, HTTPMethod.PATCH, HTTPStatus.OK),
        (delete, HTTPMethod.DELETE, HTTPStatus.OK),
    ],
    ids=["get", "post", "put", "patch", "delete"],
)
def test_supported_methods(
    client: Client,
    mount_group: MountControllerGroup,
    decorator: Callable[..., Any],
    method: HTTPMethod,
    status_code: HTTPStatus,
) -> None:
    class Example(PydanticGroup):
        @decorator
        def action(self) -> str:
            return "ok"

    mount_group(Example)
    response = client.generic(method, "/api/")

    assert response.status_code == status_code
    assert response.json() == "ok"


def test_http_named_descriptors_do_not_leak_into_other_paths(client: Client, mount_group: MountControllerGroup) -> None:
    class Example(PydanticGroup):
        @get("read/")
        def get(self) -> str:
            return "read"

        @post("write/")
        def post(self) -> str:
            return "write"

    mount_group(Example)

    assert client.get("/api/read/").json() == "read"
    assert client.post("/api/write/").json() == "write"
    assert client.post("/api/read/").status_code == HTTPStatus.METHOD_NOT_ALLOWED
    assert client.get("/api/write/").status_code == HTTPStatus.METHOD_NOT_ALLOWED
