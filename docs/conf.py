from __future__ import annotations

import doctest
import sys
import tomllib
from pathlib import Path
from typing import TYPE_CHECKING

from docutils import nodes
from sphinx import addnodes
from sphinx_iconify.roles import iconify_icon


if TYPE_CHECKING:
    from typing import NoReturn

    from sphinx.application import Sphinx
    from sphinx.util.docutils import SphinxTranslator


_ROOT = Path(__file__).parents[1]
sys.path.insert(0, str(_ROOT))

_project_metadata = tomllib.loads((_ROOT / "pyproject.toml").read_text(encoding="utf-8"))["project"]

project = str(_project_metadata["name"]).replace("_", "-")
author = ", ".join(person["name"] for person in _project_metadata.get("authors", []))
copyright = author  # noqa: A001
version = str(_project_metadata["version"])
release = version
language = "en"

extensions = [
    "sphinx.ext.autodoc",
    "sphinx.ext.doctest",
    "sphinx.ext.intersphinx",
    "sphinx.ext.napoleon",
    "sphinx.ext.viewcode",
    "sphinx_autodoc_typehints",
    "myst_parser",
    "sphinx_design",
    "sphinx_copybutton",
    "sphinx_contributors",
    "sphinx_tabs.tabs",
    "sphinx_iconify",
    "sphinxcontrib.mermaid",
    "sphinx_llm_friendly",
]

exclude_patterns = ["_build", "research/**"]
nitpicky = True
intersphinx_mapping = {
    "python": ("https://docs.python.org/3/", None),
    "django": ("https://docs.djangoproject.com/en/stable/", None),
    "dmr": ("https://django-modern-rest.readthedocs.io/en/stable/", None),
}
nitpick_ignore = [
    # Internal type parameters and Django's undocumented URL pattern class.
    ("py:class", "~_Params"),
    ("py:class", "dmr_controller_group.decorators._ReturnT"),
    ("py:class", "django.urls.resolvers.URLPattern"),
]

autodoc_typehints = "description"
always_document_param_types = True

napoleon_google_docstring = True
napoleon_numpy_docstring = False
napoleon_use_param = True
napoleon_use_rtype = True

doctest_default_flags = doctest.ELLIPSIS | doctest.NORMALIZE_WHITESPACE

html_theme = "shibuya"
html_theme_options = {
    "accent_color": "blue",
    "github_url": "https://github.com/Rub1kCube/dmr-controller-group",
}
html_context = {
    "source_type": "github",
    "source_user": "Rub1kCube",
    "source_repo": "dmr-controller-group",
    "source_version": "main",
    "source_docs_path": "/docs/",
}
html_static_path = ["_static"]
html_css_files = ["custom.css"]


def _skip_iconify(_translator: SphinxTranslator, _node: nodes.Node) -> NoReturn:
    """Skip decorative nodes in generated Markdown pages."""
    raise nodes.SkipNode


def setup(app: Sphinx) -> dict[str, bool]:
    """Support extension nodes when building Markdown."""
    app.add_node(iconify_icon, override=True, llm_markdown=(_skip_iconify, None))
    app.add_node(addnodes.desc_type_parameter_list, override=True, llm_markdown=(_skip_iconify, None))
    return {"parallel_read_safe": True, "parallel_write_safe": True}
