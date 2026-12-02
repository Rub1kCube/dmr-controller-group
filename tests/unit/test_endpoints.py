import inspect
from http import HTTPMethod
from typing import assert_type

from dmr import Path, modify

from dmr_controller_group import get
from dmr_controller_group.endpoints import RoutedEndpoint
from tests.fixtures.controllers import PydanticGroup
from tests.fixtures.models import PostId
from tests.helpers import view_class


def test_descriptor_preserves_binding_signature_and_original_metadata() -> None:
    class Example(PydanticGroup):
        @get("<int:post_id>/")
        @modify(tags=["original"])
        def action(self, parsed_path: Path[PostId]) -> int:
            return parsed_path.post_id

    endpoint = Example.action

    assert isinstance(endpoint, RoutedEndpoint)
    assert endpoint.owner is Example
    assert endpoint.attribute == "action"
    assert_type(Example().action(PostId(post_id=42)), int)

    assert Example.action(Example(), PostId(post_id=12)) == 12
    assert list(inspect.signature(Example().action).parameters) == ["parsed_path"]
    original_metadata = endpoint.function.__dict__.copy()
    first = view_class(Example.as_urls()[0]).api_endpoints[HTTPMethod.GET]
    second = view_class(Example.as_urls()[0]).api_endpoints[HTTPMethod.GET]

    assert first is not second
    assert first.metadata.tags == second.metadata.tags == ["original"]
    assert endpoint.function.__name__ == "action"
    assert endpoint.function.__dict__ == original_metadata
