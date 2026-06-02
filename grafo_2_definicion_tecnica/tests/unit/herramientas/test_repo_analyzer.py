"""Tests for grafo_2.herramientas.repo_analyzer."""
from __future__ import annotations

import asyncio
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from grafo_2.herramientas.repo_analyzer import (
    _build_clone_url,
    _build_tree,
    _read_manifests,
    _read_readme,
    analizar_repositorio,
)


class TestBuildCloneUrl:
    def test_returns_url_unchanged_if_no_token(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.delenv("REPO_ACCESS_TOKEN", raising=False)
        assert _build_clone_url("https://github.com/org/repo") == "https://github.com/org/repo"

    def test_injects_token_into_https_url(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setenv("REPO_ACCESS_TOKEN", "mytoken123")
        result = _build_clone_url("https://github.com/org/repo")
        assert result == "https://mytoken123@github.com/org/repo"

    def test_non_https_url_returned_unchanged(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setenv("REPO_ACCESS_TOKEN", "mytoken123")
        url = "git@github.com:org/repo.git"
        assert _build_clone_url(url) == url


class TestBuildTree:
    def test_builds_tree_from_temp_dir(self, tmp_path: Path) -> None:
        (tmp_path / "src").mkdir()
        (tmp_path / "src" / "main.py").write_text("# main")
        (tmp_path / "README.md").write_text("# README")

        tree = _build_tree(tmp_path)
        assert any("src/" in line for line in tree)
        assert any("README.md" in line for line in tree)

    def test_ignores_node_modules(self, tmp_path: Path) -> None:
        (tmp_path / "node_modules").mkdir()
        (tmp_path / "node_modules" / "lib.js").write_text("")
        tree = _build_tree(tmp_path)
        assert all("node_modules" not in line for line in tree)

    def test_ignores_dot_dirs(self, tmp_path: Path) -> None:
        (tmp_path / ".git").mkdir()
        (tmp_path / ".git" / "config").write_text("")
        tree = _build_tree(tmp_path)
        assert all(".git" not in line for line in tree)

    def test_depth_limit(self, tmp_path: Path) -> None:
        # Create 5 levels deep
        deep = tmp_path
        for i in range(5):
            deep = deep / f"level{i}"
            deep.mkdir()
        (deep / "deep_file.txt").write_text("")

        tree = _build_tree(tmp_path)
        # Depth 3 limit means level4 content should not appear
        assert not any("deep_file" in line for line in tree)


class TestReadManifests:
    def test_reads_package_json(self, tmp_path: Path) -> None:
        (tmp_path / "package.json").write_text('{"name": "test"}')
        manifests = _read_manifests(tmp_path)
        assert "package.json" in manifests
        assert "test" in manifests["package.json"]

    def test_reads_pyproject_toml(self, tmp_path: Path) -> None:
        (tmp_path / "pyproject.toml").write_text("[project]\nname = 'myapp'")
        manifests = _read_manifests(tmp_path)
        assert "pyproject.toml" in manifests

    def test_skips_missing_files(self, tmp_path: Path) -> None:
        manifests = _read_manifests(tmp_path)
        assert manifests == {}


class TestReadReadme:
    def test_reads_readme_md(self, tmp_path: Path) -> None:
        (tmp_path / "README.md").write_text("# Title\nDescription")
        snippet = _read_readme(tmp_path)
        assert "Title" in snippet

    def test_truncates_long_readme(self, tmp_path: Path) -> None:
        lines = [f"Line {i}" for i in range(300)]
        (tmp_path / "README.md").write_text("\n".join(lines))
        snippet = _read_readme(tmp_path)
        assert "omitidas" in snippet

    def test_returns_empty_if_no_readme(self, tmp_path: Path) -> None:
        assert _read_readme(tmp_path) == ""


class TestAnalizarRepositorio:
    async def test_returns_none_on_clone_failure(self) -> None:
        proc = MagicMock()
        proc.returncode = 1
        proc.communicate = AsyncMock(return_value=(b"", b"fatal: not a repo"))

        with patch("asyncio.create_subprocess_exec", return_value=proc), \
             patch("asyncio.wait_for", return_value=(b"", b"fatal")):
            result = await analizar_repositorio("https://github.com/org/repo")
        assert result is None

    async def test_returns_dict_on_success(self, tmp_path: Path) -> None:
        (tmp_path / "README.md").write_text("# Test")
        (tmp_path / "package.json").write_text('{"name":"t"}')

        proc = MagicMock()
        proc.returncode = 0

        async def fake_wait_for(coro, timeout):  # noqa: ANN001
            return (b"", b"")

        with patch("asyncio.create_subprocess_exec", return_value=proc), \
             patch("asyncio.wait_for", side_effect=fake_wait_for), \
             patch("tempfile.mkdtemp", return_value=str(tmp_path)), \
             patch("shutil.rmtree"):
            result = await analizar_repositorio("https://github.com/org/repo")

        assert result is not None
        assert result["repo_url"] == "https://github.com/org/repo"
        assert "tree" in result
        assert "manifests" in result
        assert "readme_snippet" in result

    async def test_returns_none_on_timeout(self) -> None:
        proc = MagicMock()

        with patch("asyncio.create_subprocess_exec", return_value=proc), \
             patch("asyncio.wait_for", side_effect=asyncio.TimeoutError):
            result = await analizar_repositorio("https://github.com/org/repo")
        assert result is None

    async def test_returns_none_on_unexpected_error(self) -> None:
        with patch("asyncio.create_subprocess_exec", side_effect=OSError("no git")):
            result = await analizar_repositorio("https://github.com/org/repo")
        assert result is None
