Configuration and error handling
================================

Base controller
---------------

``ControllerGroup[Serializer]`` uses the standard DMR controller
with the specified serializer. The type parameter is inherited
and can be specialized in subclasses.

``base_controller_cls`` selects a custom base class for all generated controllers
and takes priority over the type parameter. When an explicit base is provided,
the type parameter can be omitted. Parameterized bases are also supported,
for example, ``base_controller_cls = CustomController[PydanticSerializer]``.

.. important::

   The base controller must be abstract, have a concrete serializer,
   and define no HTTP handlers for business operations. The ``meta`` method,
   including DMR's OPTIONS mixins, is allowed.

Without a concrete serializer or ``base_controller_cls``, ``as_urls()``
raises ``RouteConfigurationError``. An unspecialized generic group
can be used as a base class but cannot be registered directly.

Group attributes
----------------

You can override configurable ``Controller`` attributes directly on the group:
``auth``, ``throttling``, ``parsers``, ``renderers``, ``responses``,
``validate_responses``, ``endpoint_cls``, OpenAPI settings, and others.

.. note::

   Group attributes apply to every path and take priority over ``base_controller_cls``.
   Values not set on the group are inherited from the base controller.

.. code-block:: python

   from collections.abc import Sequence
   from typing import ClassVar

   from dmr import modify
   from dmr.plugins.pydantic import PydanticSerializer

   from dmr_controller_group import ControllerGroup, get


   class Posts(ControllerGroup[PydanticSerializer]):
       tags: ClassVar[Sequence[str]] = ("posts",)
       summary: ClassVar[str] = "Post operations"
       deprecated: ClassVar[bool] = True
       validate_responses: ClassVar[bool] = True

       @get("")
       @modify(deprecated=False, operation_id="listPosts")
       def listing(self) -> list[str]:
           return []

See the `DMR Controller reference
<https://django-modern-rest.readthedocs.io/en/stable/pages/api-reference/using-controller.html>`_
for attribute descriptions. The controller validator, ``endpoint_cls``, and ``get_schema()``
receive the completed controller for a specific path. Declare custom base controller
methods on the group for type checking when needed.

Method decorators
-----------------

.. important::

   Place the route decorator (``@get``, ``@post``, and others) above DMR decorators.

.. code-block:: python

   @get("public/")
   @modify(auth=[], throttling=[], tags=["public"])
   def public(self) -> str:
       return "public"

DMR's ``modify``, ``validate``, their lazy variants, and ``endpoint_decorator`` are supported.
Lazy callbacks receive the concrete generated DMR controller.
The original function retains its name, wrappers, annotations, and DMR metadata.
DMR receives an independent copy named after the corresponding HTTP method.

Class decorators
----------------

``controller_decorators`` are applied to each completed DMR controller,
after its ``api_endpoints`` and ``is_async`` are known and before ``as_view()`` is called.
The sequence follows Python decorator order:
``(outer, inner)`` produces ``outer(inner(controller))``.

.. code-block:: python

   from collections.abc import Sequence
   from typing import ClassVar

   from django.views.decorators.cache import never_cache
   from dmr.decorators import dispatch_decorator
   from dmr.plugins.pydantic import PydanticSerializer

   from dmr_controller_group import ControllerGroup, get
   from dmr_controller_group.groups import ControllerDecorator


   class UncachedPosts(ControllerGroup[PydanticSerializer]):
       controller_decorators: ClassVar[Sequence[ControllerDecorator]] = (
           dispatch_decorator(never_cache),
       )

       @get("sync/")
       def listing(self) -> list[str]:
           return []

       @get("async/")
       async def recent(self) -> list[str]:
           return []

The library marks ``dispatch`` on asynchronous controllers as a coroutine function
before applying class decorators. A custom ``dispatch`` on such a controller
must return an awaitable in every branch, and decorators must support async calls.

Error handling
--------------

A group can declare ``handle_error`` (sync) and ``handle_async_error`` (async)
with DMR signatures, including both in the same group. These hooks take priority
over the base controller's implementations; ``super()`` calls are preserved.

OpenAPI
-------

DMR generates ``operation_id`` values automatically. They remain stable across
repeated compilation and reordered routes. Set an explicit ``operation_id``
with ``@modify(operation_id="listPosts")``.
