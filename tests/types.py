from typing import Protocol

from dmr.routing import Router

from dmr_controller_group import ControllerGroup


class MountControllerGroup(Protocol):
    """Register a group in an isolated URL configuration for one test."""

    def __call__(self, controller: type[ControllerGroup], prefix: str = "api/") -> Router: ...
