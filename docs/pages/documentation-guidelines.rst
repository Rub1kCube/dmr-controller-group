Working on documentation
========================

Documentation lives in ``docs/`` and is built with Sphinx.
Pages primarily use reStructuredText (``.rst``); Markdown (``.md``)
is supported through MyST. Build output goes into ``docs/_build/``
and is not committed to Git.

Environment setup
-----------------

From the project root, run:

.. code-block:: bash

   just install

This also installs the ``docs`` dependency group.
To install only the project and documentation tools, use:

.. code-block:: bash

   uv sync --no-default-groups --group docs

Building and previewing
-----------------------

Run these commands from the project root:

.. code-block:: bash

   just docs
   just docs-serve

``just docs`` cleans the previous build and creates HTML in ``docs/_build/html/``.
``just docs-serve`` builds the documentation and serves it at
``http://127.0.0.1:8000``. To use another port, run ``just docs-serve 8080``.
Rebuild after editing pages. Stop the server with ``Ctrl+C``.

You can also select specific Sphinx targets:

.. code-block:: bash

   just docs html doctest

Checks before committing
------------------------

.. code-block:: bash

   just docs-check
   just docs-linkcheck

``just docs-check`` performs a clean HTML build, runs doctest examples,
and checks that ``llms.txt`` and ``index.md`` exist for use by LLM tools.
Sphinx warnings are treated as errors: fix invalid references,
missing pages, and markup errors.

``just docs-linkcheck`` checks external links and requires network access.
Run it after changing external resource URLs.

Adding pages
------------

* Create a file in ``docs/pages/`` and add its path without the extension
  to the appropriate ``toctree`` in ``docs/index.rst``.
* Every page must have a title. In reStructuredText, the underline
  must be at least as long as the title.
* Use the ``:doc:`` and ``:ref:`` roles for internal links.
  For example, ``:doc:`installation``` links to the
  :doc:`installation` page in the current directory.
* Put commands and code examples in ``code-block`` directives with a language.
* Update pages and docstrings alongside code when the public API changes.

Use the ``doctest`` directive for examples with expected output.
They are executed by ``just docs-check``:

.. code-block:: rst

   .. doctest::

      >>> sum([1, 2, 3])
      6

.. doctest::

   >>> sum([1, 2, 3])
   6

Configuration
-------------

``docs/conf.py`` contains Sphinx, Shibuya theme, and extension settings.
The project name, author, and version come from ``pyproject.toml``.
Additional styles live in ``docs/_static/custom.css``.
