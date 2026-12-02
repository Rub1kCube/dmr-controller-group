from collections.abc import Sequence
from typing import ClassVar, Generic, TypeVar

import pytest
from django.test import Client
from dmr import Body, Controller
from dmr.plugins.pydantic import PydanticSerializer
from dmr.serializer import BaseSerializer
from dmr.types import EMPTY

from dmr_controller_group import ControllerGroup, get, post
from tests.fixtures.controllers import BaseController
from tests.fixtures.models import CreateBody
from tests.helpers import view_class
from tests.types import MountControllerGroup


_SerializerT = TypeVar("_SerializerT", bound=BaseSerializer)
_ModelT = TypeVar("_ModelT")


@pytest.mark.parametrize("use_custom_base", [False, True], ids=["generic-serializer", "explicit-base"])
def test_inherited_serializer_and_generic_models(
    client: Client, mount_group: MountControllerGroup, use_custom_base: bool
) -> None:
    class Reusable(ControllerGroup[_SerializerT], Generic[_SerializerT, _ModelT]):
        @post("")
        def echo(self, parsed_body: Body[_ModelT]) -> _ModelT:
            return parsed_body

    class Concrete(Reusable[PydanticSerializer, CreateBody]):
        pass

    class Child(Concrete):
        if use_custom_base:
            base_controller_cls: ClassVar[type[Controller[BaseSerializer]] | None] = BaseController

    router = mount_group(Child)

    assert view_class(router.urls[0]).serializer is PydanticSerializer
    response = client.post("/api/", {"title": "inherited"}, content_type="application/json")

    assert response.status_code == 201
    assert response.json() == {"title": "inherited"}


def test_custom_base_takes_priority_over_generic_serializer(client: Client, mount_group: MountControllerGroup) -> None:
    class OtherSerializer(PydanticSerializer):
        pass

    class CustomBase(Controller[PydanticSerializer]):
        is_abstract = True
        tags: ClassVar[Sequence[str] | EMPTY | None] = ["custom base"]

    class Posts(ControllerGroup[OtherSerializer]):
        base_controller_cls: ClassVar[type[Controller[BaseSerializer]] | None] = CustomBase

        @get("")
        def listing(self) -> str:
            return "ok"

    router = mount_group(Posts)
    controller = view_class(router.urls[0])

    assert controller.serializer is PydanticSerializer
    assert controller.tags == ["custom base"]
    assert CustomBase in controller.__mro__
    assert client.get("/api/").json() == "ok"


def test_parameterized_standard_controller_can_be_an_explicit_base(
    client: Client, mount_group: MountControllerGroup
) -> None:
    class Posts(ControllerGroup):
        base_controller_cls: ClassVar[type[Controller[BaseSerializer]] | None] = Controller[PydanticSerializer]

        @get("")
        def listing(self) -> str:
            return "ok"

    router = mount_group(Posts)

    assert view_class(router.urls[0]).serializer is PydanticSerializer
    assert client.get("/api/").json() == "ok"


def test_parameterized_custom_controller_can_be_an_explicit_base(
    client: Client, mount_group: MountControllerGroup
) -> None:
    class CustomBase(Controller[_SerializerT]):
        is_abstract = True

        def helper(self) -> str:
            return "custom base"

    class Posts(ControllerGroup):
        base_controller_cls: ClassVar[type[Controller[BaseSerializer]] | None] = CustomBase[PydanticSerializer]

        @get("")
        def listing(self) -> str:
            assert isinstance(self, CustomBase)
            return self.helper()

    router = mount_group(Posts)

    assert view_class(router.urls[0]).serializer is PydanticSerializer
    assert client.get("/api/").json() == "custom base"
