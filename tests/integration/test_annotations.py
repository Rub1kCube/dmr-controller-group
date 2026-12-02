from __future__ import annotations

from django.test import Client
from dmr import Body, Query, modify
from dmr.plugins.pydantic import PydanticSerializer
from pydantic import BaseModel

from dmr_controller_group import ControllerGroup, post
from tests.types import MountControllerGroup


class Payload(BaseModel):
    title: str


class Filters(BaseModel):
    term: str


def test_string_annotations_and_keyword_defaults(client: Client, mount_group: MountControllerGroup) -> None:
    class Example(ControllerGroup[PydanticSerializer]):
        @post("")
        @modify(tags=["future annotations"])
        def echo(self, parsed_body: Body[Payload], *, parsed_query: Query[Filters | None] = None) -> Payload:
            if parsed_query is None:
                return parsed_body
            return Payload(title=parsed_query.term)

    mount_group(Example)
    default = client.post("/api/", {"title": "original"}, content_type="application/json")
    explicit = client.post("/api/?term=filtered", {"title": "original"}, content_type="application/json")

    assert default.status_code == explicit.status_code == 201
    assert default.json() == {"title": "original"}
    assert explicit.json() == {"title": "filtered"}
