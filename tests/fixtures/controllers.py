from typing import ClassVar

from dmr import Controller
from dmr.plugins.pydantic import PydanticSerializer
from dmr.serializer import BaseSerializer

from dmr_controller_group import ControllerGroup


class BaseController(Controller[PydanticSerializer]):
    is_abstract = True


class PydanticGroup(ControllerGroup):
    base_controller_cls: ClassVar[type[Controller[BaseSerializer]] | None] = BaseController
