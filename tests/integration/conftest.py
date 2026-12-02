from collections.abc import Iterator
from types import ModuleType

import pytest
from django.urls import clear_url_caches
from dmr.routing import Router
from pytest_django.fixtures import Settings

from dmr_controller_group import ControllerGroup
from tests.types import MountControllerGroup


@pytest.fixture
def mount_group(settings: Settings) -> Iterator[MountControllerGroup]:
    """Install the group's routes and clear resolver caches after the test."""

    def install(controller: type[ControllerGroup], prefix: str = "api/") -> Router:
        router = Router(prefix, controller.as_urls())
        urlconf = ModuleType("test_urlconf")
        setattr(urlconf, "urlpatterns", [router.to_urlpatterns()])
        settings.ROOT_URLCONF = urlconf
        clear_url_caches()
        return router

    yield install
    clear_url_caches()
