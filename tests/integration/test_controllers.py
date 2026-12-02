from collections.abc import Sequence
from http import HTTPMethod
from typing import Any, ClassVar, override

from django.test import Client
from dmr import Controller
from dmr.serializer import BaseSerializer
from dmr.types import EMPTY

from dmr_controller_group import ControllerGroup, get
from tests.fixtures.controllers import BaseController, PydanticGroup
from tests.helpers import view_class
from tests.types import MountControllerGroup


def test_base_settings_helpers_and_setup_are_used(client: Client, mount_group: MountControllerGroup) -> None:
    class CustomBase(BaseController):
        is_abstract = True
        csrf_exempt = False
        login_required = True
        tags: ClassVar[Sequence[str] | EMPTY | None] = ["custom"]

        @override
        def setup(self, request: Any, *args: Any, **kwargs: Any) -> None:
            assert set(type(self).api_endpoints) == {HTTPMethod.GET}
            super().setup(request, *args, **kwargs)

        def helper(self) -> str:
            return "from base"

    class Example(ControllerGroup):
        base_controller_cls: ClassVar[type[Controller[BaseSerializer]] | None] = CustomBase

        @get("")
        def action(self) -> str:
            assert isinstance(self, CustomBase)
            return self.helper()

    router = mount_group(Example)

    assert client.get("/api/").json() == "from base"
    callback = router.urls[0].callback

    assert not getattr(callback, "csrf_exempt", False)
    assert getattr(callback, "login_required") is True
    assert view_class(router.urls[0]).tags == ["custom"]


def test_async_base_dispatch_can_await_method_not_allowed(client: Client, mount_group: MountControllerGroup) -> None:
    class CustomBase(BaseController):
        is_abstract = True

        @override
        async def dispatch(self, request: Any, *args: Any, **kwargs: Any) -> Any:  # type: ignore[override]
            if request.method not in self.api_endpoints:
                return await self.handle_method_not_allowed(request.method)  # type: ignore[misc]
            return await super().dispatch(request, *args, **kwargs)  # type: ignore[misc]

    class Example(PydanticGroup):
        base_controller_cls: ClassVar[type[Controller[BaseSerializer]] | None] = CustomBase

        @get("")
        async def action(self) -> str:
            return "ok"

    mount_group(Example)

    assert client.get("/api/").json() == "ok"
    response = client.post("/api/")

    assert response.status_code == 405
    assert response["Allow"] == HTTPMethod.GET
