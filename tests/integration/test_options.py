from typing import ClassVar

from django.test import Client
from dmr import Controller
from dmr.options_mixins import AsyncMetaMixin, MetaMixin
from dmr.serializer import BaseSerializer

from dmr_controller_group import get, post
from tests.fixtures.controllers import BaseController, PydanticGroup
from tests.types import MountControllerGroup


def test_meta_mixin_is_inherited_from_base_controller(client: Client, mount_group: MountControllerGroup) -> None:
    class CustomBase(MetaMixin, BaseController):
        is_abstract = True

    class Example(PydanticGroup):
        base_controller_cls: ClassVar[type[Controller[BaseSerializer]] | None] = CustomBase

        @get("")
        def read(self) -> str:
            return "ok"

        @post("")
        def create(self) -> str:
            return "created"

    mount_group(Example)
    response = client.options("/api/")

    assert response.status_code == 204
    assert response["Allow"] == "GET, OPTIONS, POST"


def test_async_meta_mixin_is_inherited_from_base_controller(client: Client, mount_group: MountControllerGroup) -> None:
    class CustomBase(AsyncMetaMixin, BaseController):
        is_abstract = True

    class Example(PydanticGroup):
        base_controller_cls: ClassVar[type[Controller[BaseSerializer]] | None] = CustomBase

        @get("")
        async def read(self) -> str:
            return "ok"

    mount_group(Example)
    response = client.options("/api/")

    assert response.status_code == 204
    assert response["Allow"] == "GET, OPTIONS"
