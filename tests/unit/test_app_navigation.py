"""App sections and the cast-section switch (``app-navigation`` spec)."""
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
SWITCH = "FLYCASTSIM_SHOW_CAST"
VIDEO_SWITCH = "FLYCASTSIM_SHOW_VIDEO"
CAST = "Sample fly cast"
VIDEO = "Stroke from video"


def _app(monkeypatch, switch=None, video=None):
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


def _sections(app):
    """Section labels as shown in the sidebar selector."""
    return list(app.sidebar.selectbox[0].options)


def _text(app):
    """All markdown-like text on the page."""
    parts = [m.value for m in app.markdown]
    parts += [e.value for kind in ("info", "warning", "success", "caption")
              for e in getattr(app, kind)]
    return "\n".join(parts)


def test_default_sections_hide_cast(monkeypatch):
    """Without the switch only the three finished sections are offered."""
    app = _app(monkeypatch)
    assert not app.exception
    assert _sections(app) == ["Introduction", "Simple 1D model",
                              "Rod parameters"]


def test_cast_switch_shows_cast_section(monkeypatch):
    """With the switch on the cast section is last and renders."""
    app = _app(monkeypatch, "1")
    assert _sections(app) == ["Introduction", "Simple 1D model",
                              "Rod parameters", CAST]
    app.sidebar.selectbox[0].set_value((CAST, 2)).run()
    assert not app.exception
    assert "Cast #1" in _text(app)
    # The page waits for "Run simulation"; no simulation runs here.
    assert "Run simulation" in _text(app)


@pytest.mark.parametrize("value, shown", [
    ("true", True), ("YES", True), ("on", True), (" 1 ", True),
    ("0", False), ("false", False), ("", False), ("maybe", False),
])
def test_cast_switch_values(value, shown, monkeypatch):
    """Only 1/true/yes/on (any letter case) turn the section on."""
    monkeypatch.syspath_prepend(str(ROOT))
    from rod_profile_pages import cast_page_enabled

    monkeypatch.setenv(SWITCH, value)
    assert cast_page_enabled() is shown
    monkeypatch.delenv(SWITCH)
    assert cast_page_enabled() is False


@pytest.mark.parametrize("switch", [None, "1"])
def test_intro_presents_workflow(switch, monkeypatch):
    """The Introduction lists the five steps and what is available."""
    text = _text(_app(monkeypatch, switch))
    for step in ("Simple 1-D model", "Rod characteristics",
                 "Line and leader characteristics", "Casting parameters",
                 "Simulate a fly cast"):
        assert step in text
    not_yet = text.count("Not yet available in this app.")
    if switch is None:
        assert not_yet == 3
    else:
        assert not_yet == 2
        assert f"Available in **{CAST}**" in text


@pytest.mark.parametrize("switch", [None, "1"])
def test_intro_links_source(switch, monkeypatch):
    """The Introduction links the source and names both licences."""
    text = _text(_app(monkeypatch, switch))
    assert "https://github.com/grunde73/flycastsim" in text
    assert "AGPL-3.0-or-later" in text and "CC BY-SA 4.0" in text


def test_hidden_cast_is_not_mentioned(monkeypatch):
    """With the switch off no visible page points at the cast section."""
    app = _app(monkeypatch)
    assert CAST.lower() not in _text(app).lower()
    app.sidebar.selectbox[0].set_value(("Rod parameters", 3)).run()
    app.radio(key="rod_view").set_value("Stiffness profiles").run()
    assert not app.exception
    text = _text(app)
    assert "Stiffness profiles" in text
    assert CAST.lower() not in text.lower()


@pytest.mark.parametrize("value, shown", [
    ("1", True), ("TRUE", True), ("on", True), ("yes", True),
    ("0", False), ("", False), ("maybe", False),
])
def test_video_switch_values(value, shown, monkeypatch):
    """Only 1/true/yes/on (any letter case) turn the video section on."""
    monkeypatch.syspath_prepend(str(ROOT))
    from rod_profile_pages import video_page_enabled

    monkeypatch.setenv(VIDEO_SWITCH, value)
    assert video_page_enabled() is shown
    monkeypatch.delenv(VIDEO_SWITCH)
    assert video_page_enabled() is False


def test_video_switch_adds_section_before_cast(monkeypatch):
    """With the video switch on, its section follows Rod parameters, before the cast."""
    app = _app(monkeypatch, video="1")
    assert _sections(app) == ["Introduction", "Simple 1D model",
                              "Rod parameters", VIDEO]
    app = _app(monkeypatch, switch="1", video="1")
    assert _sections(app) == ["Introduction", "Simple 1D model",
                              "Rod parameters", VIDEO, CAST]


def test_video_section_without_opencv(monkeypatch):
    """Without OpenCV the section shows the install hint and no controls."""
    import importlib.util

    real = importlib.util.find_spec
    monkeypatch.setattr(importlib.util, "find_spec",
                        lambda name, *a: None if name == "cv2" else real(name, *a))
    app = _app(monkeypatch, video="1")
    app.sidebar.selectbox[0].set_value((VIDEO, 4)).run()
    assert not app.exception
    assert "uv sync --extra video" in _text(app)
    assert not app.text_input


def test_video_section_renders(monkeypatch):
    """The video section renders with the switch on, with or without OpenCV."""
    app = _app(monkeypatch, video="1")
    app.sidebar.selectbox[0].set_value((VIDEO, 4)).run()
    assert not app.exception
    assert "Stroke from video" in _text(app)


def test_browse_fills_path(monkeypatch, tmp_path):
    """The Browse folder button puts the dialog's pick in the path field."""
    pytest.importorskip("cv2")
    import subprocess

    calls = []

    def fake_run(cmd, **kwargs):
        calls.append(cmd)
        return subprocess.CompletedProcess(cmd, 0, stdout=f"{tmp_path}\n", stderr="")

    monkeypatch.setattr(subprocess, "run", fake_run)
    app = _app(monkeypatch, video="1")
    app.sidebar.selectbox[0].set_value((VIDEO, 4)).run()
    app.button[1].click().run()
    assert not app.exception
    assert calls and "folder" in " ".join(calls[0])
    assert app.text_input(key="vid_path").value == str(tmp_path)


def test_video_page_loads_image_folder(monkeypatch, tmp_path):
    """A folder of frames loads: the frame-rate field appears and the slider spans it."""
    cv2 = pytest.importorskip("cv2")
    import numpy as np

    for i in range(5):
        cv2.imwrite(str(tmp_path / f"img{i + 1}.png"), np.zeros((40, 40), np.uint8))
    app = _app(monkeypatch, video="1")
    app.sidebar.selectbox[0].set_value((VIDEO, 4)).run()
    app.text_input(key="vid_path").set_value(str(tmp_path)).run()
    app.number_input(key="vid_fps_folder").set_value(500.0).run()
    assert not app.exception
    frame = app.slider(key="vid_frame")
    assert frame.max == 4
    # Zoom shows the full frame beside the crop, with no mode switch.
    app.checkbox(key="vid_zoom").check().run()
    assert not app.exception
    assert "Full frame: click to move the zoom" in _text(app)
