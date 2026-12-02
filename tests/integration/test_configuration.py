from collections.abc import Sequence
from typing import Any, ClassVar, Self, override

from django.test import Client
from dmr import modify
from dmr.openapi import build_schema
from dmr.security import AsyncAuth, SyncAuth
from dmr.security.http import HttpBasicSyncAuth
from dmr.types import EMPTY

from dmr_controller_group import get
from tests.fixtures.controllers import PydanticGroup
from tests.types import MountControllerGroup


class DenyAuth(HttpBasicSyncAuth):
    @override
    def authenticate(self, endpoint: Any, controller: Any, username: str, password: str) -> Self | None:
        return None


def test_class_auth_and_endpoint_disable(client: Client, mount_group: MountControllerGroup) -> None:
    class Base(PydanticGroup):
        auth: ClassVar[Sequence[SyncAuth] | Sequence[AsyncAuth] | EMPTY | None] = [DenyAuth()]

    class Example(Base):
        @get("private/")
        def private(self) -> str:
            return "private"

        @get("public/")
        @modify(auth=[])
        def public(self) -> str:
            return "public"

        @get("async/")
        @modify(auth=[])
        async def async_public(self) -> str:
            return "async public"

    router = mount_group(Example)

    assert client.get("/api/private/").status_code == 401
    assert client.get("/api/public/").json() == "public"
    assert client.get("/api/async/").json() == "async public"
    schema = build_schema(router)

    assert schema.paths is not None
    private = schema.paths["/api/private/"].get
    public = schema.paths["/api/public/"].get

    assert private is not None
    assert public is not None
    assert private.security
    assert not public.security
    assert schema.components is not None
    assert schema.components.security_schemes
