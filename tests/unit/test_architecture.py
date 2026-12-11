"""Tests for the project constraints in ``openspec/specs/architecture``."""
import ast
import subprocess
import zipfile
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
APP_FILES = ["streamlit_app.py", "rod_profile_pages.py", "video_pages.py"]


def _flycastsim_imports(path):
    """Yield the dotted name of every ``flycastsim`` import in ``path``."""
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        if isinstance(node, ast.Import):
            names = [alias.name for alias in node.names]
        elif isinstance(node, ast.ImportFrom) and node.module:
            names = [f"{node.module}.{alias.name}" for alias in node.names]
        else:
            continue
        yield from (n for n in names if n.split(".")[0] == "flycastsim")


@pytest.mark.parametrize("name", APP_FILES)
def test_app_imports_only_public_api(name):
    imports = set(_flycastsim_imports(ROOT / name))
    assert imports, name
    private = {n for n in imports
               if any(part.startswith("_") for part in n.split("."))}
    assert not private, private


@pytest.fixture(scope="module")
def wheel(tmp_path_factory):
    out = tmp_path_factory.mktemp("wheel")
    subprocess.run(["uv", "build", "--wheel", "--quiet",
                    "--out-dir", str(out)], cwd=ROOT, check=True)
    return next(out.glob("*.whl"))


def test_wheel_ships_bundled_data(wheel):
    with zipfile.ZipFile(wheel) as zf:
        shipped = set(zf.namelist())
    src = ROOT / "src"
    expected = {p.relative_to(src).as_posix()
                for suffix in ("*.json", "*.csv")
                for p in (src / "flycastsim" / "data").rglob(suffix)}
    assert expected
    assert expected <= shipped


def test_wheel_states_licences(wheel):
    with zipfile.ZipFile(wheel) as zf:
        names = zf.namelist()
        meta = zf.read(next(n for n in names if n.endswith("/METADATA"))).decode()
        texts = [zf.read(n).decode() for n in names if "/licenses/" in n]
    assert "License-Expression: AGPL-3.0-or-later AND CC-BY-SA-4.0" in meta
    assert any("GNU AFFERO GENERAL PUBLIC LICENSE" in t for t in texts)
    assert any("Attribution-ShareAlike 4.0 International" in t for t in texts)
