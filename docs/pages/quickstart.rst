Quickstart
==========

Group handlers in a ``ControllerGroup`` and declare routes with decorators:

.. code-block:: python

   from dmr.plugins.pydantic import PydanticSerializer
   from dmr.routing import Router

   from dmr_controller_group import ControllerGroup, get, post


   class Posts(ControllerGroup[PydanticSerializer]):
       @get(name="posts")
       def listing(self) -> list[str]:
           return ["First post"]

       @post
       def create(self) -> str:
           return "created"

       @post("approve/")
       def approve(self) -> str:
           return "approved"


   router = Router("api/posts/", Posts.as_urls())
   urlpatterns = [router.to_urlpatterns()]

.. note::

   In this example, ``as_urls()`` creates two DMR controller classes: one with ``get``
   and ``post`` for the empty path, and another with ``post`` for ``approve/``.
   Python method names are independent of HTTP methods.

See :doc:`routing` for route ordering and inheritance,
and :doc:`configuration` for custom base controllers and shared group settings.
