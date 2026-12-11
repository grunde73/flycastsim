"""Shared helpers for the app tests: run the app with its switches set."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SWITCH = "FLYCASTSIM_SHOW_CAST"
VIDEO_SWITCH = "FLYCASTSIM_SHOW_VIDEO"
CAST = "Sample fly cast"
VIDEO = "Stroke from video"


def run_app(monkeypatch, switch=None, video=None):
    """Run the app with the switches unset (``None``) or set to the given values."""
    from streamlit.testing.v1 import AppTest

    monkeypatch.syspath_prepend(str(ROOT))
    monkeypatch.chdir(ROOT)
    for name, value in ((SWITCH, switch), (VIDEO_SWITCH, video)):
        if value is None:
            monkeypatch.delenv(name, raising=False)
        else:
            monkeypatch.setenv(name, value)
    return AppTest.from_file(str(ROOT / "streamlit_app.py"),
                             default_timeout=60).run()


def sections(app):
    """Section labels as shown in the sidebar selector."""
    return list(app.sidebar.selectbox[0].options)


def page_text(app):
    """All markdown-like text on the page."""
    parts = [m.value for m in app.markdown]
    parts += [e.value for kind in ("info", "warning", "success", "caption")
              for e in getattr(app, kind)]
    return "\n".join(parts)
