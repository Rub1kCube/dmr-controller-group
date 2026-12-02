Installation
============

Works for:

- CPython 3.11+
- Django >=5.0,<6.2
- django-modern-rest 0.17

Install ``dmr-controller-group`` from PyPI using your preferred package manager:

.. tabs::

   .. tab:: :iconify:`material-icon-theme:uv` uv

      .. code-block:: console

         uv add dmr-controller-group

   .. tab:: :iconify:`devicon:poetry` Poetry

      .. code-block:: console

         poetry add dmr-controller-group

   .. tab:: :iconify:`devicon:pypi` pip

      .. code-block:: console

         pip install dmr-controller-group

.. note::

   To run the Pydantic examples, also install:

   .. code-block:: console

        pip install 'django-modern-rest[pydantic]>=0.17,<0.18'
