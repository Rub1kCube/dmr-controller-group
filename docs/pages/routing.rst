Routing
=======

The available decorators are ``get``, ``post``, ``put``, ``patch``, and ``delete``.
Each accepts a relative path and an optional URL name, ``name``.
See the `Django documentation
<https://docs.djangoproject.com/en/stable/topics/http/urls/>`_
for path and converter syntax. Place the route decorator above DMR decorators;
only one route decorator is allowed per method.

Methods with the same path share a generated DMR controller.
Each HTTP method has a single handler, such as ``get`` or ``post``.
Duplicate path and HTTP method pairs are not allowed. Setting a URL name on one
handler for the path is enough; multiple explicit names must match.

Ordering and inheritance
------------------------

Routes declared on the group come first, followed by inherited routes in MRO order.
Declaration order is preserved within each class. A route overridden by a subclass
takes its position from the subclass declaration.
Repeat the route decorator when overriding a handler.
Regular calls through instances and ``super()`` are preserved.
A group subclass can select a different ``base_controller_cls``.

Compilation
-----------

``as_urls()`` returns a list of Django URL patterns suitable for DMR's ``Router``
or Django's ``include()``. Controller classes are created when ``as_urls()`` is called,
not when decorators are applied.

Each call creates new, independent controller classes, endpoints, and URL patterns.
Class names remain stable across repeated compilation and reordered declarations.

Limitations
-----------

.. important::

   Handlers for the same path must all use ``def`` or all use ``async def``.
   A group can combine ``def`` and ``async def`` handlers
   when they belong to different paths.

The library does not add HEAD or OPTIONS automatically.
Enable OPTIONS by adding ``MetaMixin`` or ``AsyncMetaMixin`` to the base controller.
Its ``meta`` method must be synchronous for ``def`` handlers and asynchronous for
``async def`` handlers on the same path.

Declare routes by decorating regular instance methods.
HTTP handlers on a group without a route decorator raise a configuration error.
