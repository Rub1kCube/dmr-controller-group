from collections.abc import Sequence
from typing import ClassVar

from dmr import Path, modify
from dmr.openapi import build_schema
from dmr.routing import Router
from dmr.types import EMPTY

from dmr_controller_group import get, post
from tests.fixtures.controllers import PydanticGroup
from tests.fixtures.models import CreateBody, PostId


def test_operations_are_scoped_to_their_path() -> None:
    class Posts(PydanticGroup):
        """Related post actions."""

        tags: ClassVar[Sequence[str] | EMPTY | None] = ["posts"]

        @get("")
        def listing(self) -> list[str]:
            return []

        @post("")
        def create(self) -> str:
            return "created"

        @post("<int:post_id>/approve/")
        @modify(operation_id="approvePost", tags=["moderation"])
        def approve(self, parsed_path: Path[PostId]) -> int:
            return parsed_path.post_id

    schema = build_schema(Router("api/posts/", Posts.as_urls()))

    assert schema.paths is not None
    listing = schema.paths["/api/posts/"]
    approve = schema.paths["/api/posts/{post_id}/approve/"]

    assert listing.get is not None
    assert listing.post is not None
    assert listing.get.tags == ["posts"]
    assert listing.get.operation_id != listing.post.operation_id
    assert approve.get is None
    assert approve.post is not None
    assert approve.post.operation_id == "approvePost"
    assert approve.post.tags == ["moderation"]
    assert listing.summary == "Related post actions."


def test_rebuilding_and_adding_routes_preserves_operation_ids() -> None:
    class Example(PydanticGroup):
        @get("first/")
        def first(self) -> str:
            return "first"

        @get("second/")
        def second(self) -> str:
            return "second"

    def operation_ids() -> dict[str, str | None]:
        schema = build_schema(Router("api/", Example.as_urls()))
        assert schema.paths is not None
        return {path: item.get.operation_id for path, item in schema.paths.items() if item.get is not None}

    original = operation_ids()

    assert operation_ids() == original
    first = Example.first
    delattr(Example, "first")
    setattr(Example, "first", first)

    assert operation_ids() == original
    assert first.function.__name__ == "first"


def test_nested_repeated_mounts_preserve_components_and_router_metadata() -> None:
    class Example(PydanticGroup):
        @get("a/b/")
        def first(self) -> CreateBody:
            return CreateBody(title="first")

        @get("b/")
        async def second(self) -> int:
            return 2

    patterns = Example.as_urls()
    router = Router("api/", tags=["parent"])
    router.include(Router("one/", patterns, tags=["one"], deprecated=True))
    router.include(Router("deep/two/", patterns, tags=["two"]))
    for _ in range(2):
        schema = build_schema(router)
        assert schema.paths is not None
        assert set(schema.paths) == {"/api/one/a/b/", "/api/one/b/", "/api/deep/two/a/b/", "/api/deep/two/b/"}
        first = schema.paths["/api/one/a/b/"].get
        second = schema.paths["/api/deep/two/b/"].get
        assert first is not None
        assert second is not None
        assert first.deprecated is True
        assert second.deprecated is None
        assert set(first.tags or []) == {"parent", "one"}
        assert set(second.tags or []) == {"parent", "two"}
        assert schema.components is not None
        assert schema.components.schemas is not None
        assert "CreateBody" in schema.components.schemas


def test_hidden_operations_and_paths_remain_hidden() -> None:
    class Example(PydanticGroup):
        @get("hidden/")
        @modify(ignore_from_spec=True)
        def hidden(self) -> str:
            return "hidden"

        @get("shared/")
        @modify(ignore_from_spec=True)
        def hidden_read(self) -> str:
            return "read"

        @post("shared/")
        def visible_write(self) -> str:
            return "write"

    router = Router("api/", Example.as_urls())
    schema = build_schema(router)

    assert schema.paths is not None
    assert set(schema.paths) == {"/api/shared/"}
    assert schema.paths["/api/shared/"].get is None
    assert schema.paths["/api/shared/"].post is not None
