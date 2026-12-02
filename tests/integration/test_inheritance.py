from typing import ClassVar, override

from django.test import Client
from dmr import Controller
from dmr.serializer import BaseSerializer

from dmr_controller_group import get
from tests.fixtures.controllers import BaseController, PydanticGroup
from tests.helpers import view_class
from tests.types import MountControllerGroup


def test_subclass_order_override_helpers_and_super(client: Client, mount_group: MountControllerGroup) -> None:
    class Base(PydanticGroup):
        label = "base"

        @get("other/")
        def action(self) -> str:
            return self.label

        @get("<str:key>/")
        def fallback(self) -> str:
            return self.label

        def helper(self) -> str:
            return "helper"

    class Child(Base):
        label = "child"

        @get("special/")
        def special(self) -> str:
            return "special"

        @get("overridden/")
        @override
        def action(self) -> str:
            assert isinstance(self, Child)
            assert isinstance(self, Controller)
            assert type(self) is not Child
            return f"{super().action()} {super().helper()}"

    router = mount_group(Child)

    assert [str(url.pattern) for url in router.urls] == ["special/", "overridden/", "<str:key>/"]
    assert client.get("/api/special/").json() == "special"
    assert client.get("/api/overridden/").json() == "child helper"
    assert client.get("/api/other/").json() == "child"
    assert Base.action.function.__name__ == "action"
    assert len(Base.as_urls()) == 2


def test_inherited_group_can_choose_another_base_controller(client: Client, mount_group: MountControllerGroup) -> None:
    class Reusable(PydanticGroup):
        label: str

        @get("")
        def action(self) -> str:
            return self.label

    class CustomBase(BaseController):
        is_abstract = True
        label = "custom base"

    class Concrete(Reusable):
        base_controller_cls: ClassVar[type[Controller[BaseSerializer]] | None] = CustomBase

    router = mount_group(Concrete)

    assert client.get("/api/").json() == "custom base"
    assert issubclass(view_class(router.urls[0]), CustomBase)
    assert not issubclass(Reusable, Controller)


def test_multiple_inheritance_follows_mro(client: Client, mount_group: MountControllerGroup) -> None:
    class Left(PydanticGroup):
        @get("left/")
        def left(self) -> str:
            return "left"

        @get("shared/")
        def shared(self) -> str:
            return "left shared"

    class Right(PydanticGroup):
        @get("right/")
        def right(self) -> str:
            return "right"

        @get("shared/")
        def shared(self) -> str:
            return "right shared"

    class Combined(Left, Right):
        pass

    router = mount_group(Combined)

    assert [str(url.pattern) for url in router.urls] == ["left/", "shared/", "right/"]
    assert client.get("/api/shared/").json() == "left shared"
