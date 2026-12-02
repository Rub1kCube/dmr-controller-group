from typing import Any, cast

from dmr import Controller
from dmr.serializer import BaseSerializer


def view_class(pattern: object) -> type[Controller[BaseSerializer]]:
    callback = cast("Any", pattern).callback
    return cast("type[Controller[BaseSerializer]]", callback.view_class)
