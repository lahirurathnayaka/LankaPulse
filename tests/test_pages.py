"""Smoke tests: every page renders without errors using fake data."""
import textwrap

import pytest
from streamlit.testing.v1 import AppTest

PAGES = ["overview", "history", "inflation", "exchange", "growth", "monetary", "debt", "forecast",
         "compare", "analyst", "data_manager"]
DETAIL_ITEMS = ["gdp_growth", "gdp_usd", "inflation", "population", "imf:gov_debt", "fx:USD", "fx:EUR",
                "opr", "ccpi", "does_not_exist"]

SCRIPT = textwrap.dedent("""
    import sys
    sys.path.insert(0, {root!r})
    from pathlib import Path
    from tests import fake_sources
    fake_sources.install(Path({db!r}))
    from lankapulse.ui import theme
    theme.apply()
    import importlib
    importlib.import_module("lankapulse.views.{page}").render()
""")


@pytest.mark.parametrize("page", PAGES)
def test_page_renders(page, tmp_path):
    from pathlib import Path
    root = str(Path(__file__).resolve().parent.parent)
    app = AppTest.from_string(SCRIPT.format(root=root, db=str(tmp_path / "test.db"), page=page), default_timeout=180)
    app.run()
    assert not app.exception, [e.value for e in app.exception]


@pytest.mark.parametrize("item", DETAIL_ITEMS)
def test_detail_page_renders(item, tmp_path):
    from pathlib import Path
    root = str(Path(__file__).resolve().parent.parent)
    app = AppTest.from_string(SCRIPT.format(root=root, db=str(tmp_path / "test.db"), page="detail"), default_timeout=180)
    app.query_params["id"] = item
    app.run()
    assert not app.exception, [e.value for e in app.exception]


def test_full_app_navigation(tmp_path):
    """Runs app.py itself (navigation, sidebar, logo) on the default page."""
    from pathlib import Path
    root = Path(__file__).resolve().parent.parent
    script = (f"import sys; sys.path.insert(0, {str(root)!r})\n"
              f"from pathlib import Path\nfrom tests import fake_sources\n"
              f"fake_sources.install(Path({str(tmp_path / 'app.db')!r}))\n"
              f"__file__ = {str(root / 'app.py')!r}\nexec(open(__file__).read())\n")
    app = AppTest.from_string(script, default_timeout=180)
    app.run()
    assert not app.exception, [e.value for e in app.exception]
