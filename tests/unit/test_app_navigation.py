"""App sections and their switches (``app-navigation`` spec).

Tests for the cast and video sections are in ``test_app_cast.py`` and
``test_video_pages.py``.
"""
import importlib.util

import pytest
from app_testing import CAST, page_text, run_app, sections


def test_default_sections_hide_cast(monkeypatch):
    """Without the switch only the three finished sections are offered."""
    app = run_app(monkeypatch)
    assert not app.exception
    assert sections(app) == ["Introduction", "Simple 1D model",
                              "Rod parameters"]


def test_intro_presents_workflow(monkeypatch):
    """The Introduction lists the five steps and what is available."""
    text = page_text(run_app(monkeypatch))
    for step in ("Simple 1-D model", "Rod characteristics",
                 "Line and leader characteristics", "Casting parameters",
                 "Simulate a fly cast"):
        assert step in text
    assert text.count("Not yet available in this app.") == 3


@pytest.mark.parametrize("switch", [None, "1"])
def test_intro_links_source(switch, monkeypatch):
    """The Introduction links the source and names both licences."""
    text = page_text(run_app(monkeypatch, switch))
    assert "https://github.com/grunde73/flycastsim" in text
    assert "AGPL-3.0-or-later" in text and "CC BY-SA 4.0" in text


def test_hidden_cast_is_not_mentioned(monkeypatch):
    """With the switch off no visible page points at the cast section."""
    app = run_app(monkeypatch)
    assert CAST.lower() not in page_text(app).lower()
    app.sidebar.selectbox[0].set_value(("Rod parameters", 3)).run()
    app.radio(key="rod_view").set_value("Stiffness profiles").run()
    assert not app.exception
    text = page_text(app)
    assert "Stiffness profiles" in text
    assert CAST.lower() not in text.lower()


def test_switch_without_page_hides_section(monkeypatch):
    """With a page module absent its switch does nothing."""
    real = importlib.util.find_spec
    monkeypatch.setattr(importlib.util, "find_spec",
                        lambda name, *a: (None if name in ("cast_pages", "video_pages")
                                          else real(name, *a)))
    app = run_app(monkeypatch, switch="1", video="1")
    assert not app.exception
    assert sections(app) == ["Introduction", "Simple 1D model", "Rod parameters"]
