"""repo_analyzer.py — Clona un repositorio Git y extrae su estructura para el Grafo 2.

Flujo:
  1. git clone --depth=1 <repo_url> en un directorio temporal
  2. Genera un árbol de directorios (máx. 3 niveles, excluye node_modules/.git/dist/build/__pycache__)
  3. Lee archivos de manifiesto: package.json, pyproject.toml, requirements.txt,
     Dockerfile, docker-compose.yml, .env.example, README.md (primeros 200 líneas)
  4. Limpia el directorio temporal
  5. Retorna un dict con tree + manifests + readme_snippet

El token de acceso (para repos privados) se toma de la variable de entorno REPO_ACCESS_TOKEN.
Si la variable no existe o el repo es público, se clona sin autenticación.

Falla silenciosamente: retorna None si el clone falla, para no bloquear el Grafo 2.
"""
from __future__ import annotations

import asyncio
import os
import shutil
import tempfile
from pathlib import Path
from typing import Any

import structlog

logger = structlog.get_logger(__name__)

# Carpetas ignoradas en el tree
_IGNORE = {
    "node_modules", ".git", "dist", "build", "__pycache__",
    ".next", ".nuxt", "vendor", "venv", ".venv", "env",
    "coverage", ".cache", "tmp", "temp",
}

# Archivos de manifiesto que se intentan leer completos (o hasta MAX_BYTES)
_MANIFEST_FILES = [
    "package.json",
    "package-lock.json",      # solo dependencias, resumido
    "pyproject.toml",
    "requirements.txt",
    "requirements-dev.txt",
    "Pipfile",
    "Dockerfile",
    "docker-compose.yml",
    "docker-compose.yaml",
    ".env.example",
    ".env.sample",
]
_MAX_MANIFEST_BYTES = 8_000   # recorte por archivo de manifiesto
_MAX_README_LINES = 200
_MAX_TREE_DEPTH = 3


def _build_clone_url(repo_url: str) -> str:
    """Inyecta el token en la URL si REPO_ACCESS_TOKEN está definido."""
    token = os.environ.get("REPO_ACCESS_TOKEN", "").strip()
    if not token:
        return repo_url

    # Soporta https://github.com/org/repo  → https://<token>@github.com/org/repo
    if repo_url.startswith("https://"):
        return repo_url.replace("https://", f"https://{token}@", 1)
    return repo_url


def _build_tree(root: Path, depth: int = 0) -> list[str]:
    """Genera árbol de directorios recursivamente hasta _MAX_TREE_DEPTH."""
    lines: list[str] = []
    if depth > _MAX_TREE_DEPTH:
        return lines
    try:
        entries = sorted(root.iterdir(), key=lambda p: (p.is_file(), p.name.lower()))
    except PermissionError:
        return lines

    for entry in entries:
        if entry.name in _IGNORE or entry.name.startswith("."):
            continue
        indent = "  " * depth
        if entry.is_dir():
            lines.append(f"{indent}{entry.name}/")
            lines.extend(_build_tree(entry, depth + 1))
        else:
            lines.append(f"{indent}{entry.name}")
    return lines


def _read_manifests(root: Path) -> dict[str, str]:
    """Lee archivos de manifiesto conocidos en el directorio raíz del repo."""
    manifests: dict[str, str] = {}
    for fname in _MANIFEST_FILES:
        fpath = root / fname
        if fpath.exists() and fpath.is_file():
            try:
                raw = fpath.read_bytes()[:_MAX_MANIFEST_BYTES]
                manifests[fname] = raw.decode("utf-8", errors="replace")
            except Exception:
                pass
    return manifests


def _read_readme(root: Path) -> str:
    """Lee las primeras _MAX_README_LINES líneas del README."""
    for candidate in ["README.md", "README.rst", "README.txt", "README"]:
        fpath = root / candidate
        if fpath.exists() and fpath.is_file():
            try:
                lines = fpath.read_text(encoding="utf-8", errors="replace").splitlines()
                snippet = "\n".join(lines[:_MAX_README_LINES])
                if len(lines) > _MAX_README_LINES:
                    snippet += f"\n\n[... {len(lines) - _MAX_README_LINES} líneas omitidas ...]"
                return snippet
            except Exception:
                pass
    return ""


async def analizar_repositorio(repo_url: str) -> dict[str, Any] | None:
    """Clona el repo y retorna un dict con la estructura extraída.

    Returns:
        {
            "repo_url": str,
            "tree": list[str],          # árbol de carpetas/archivos
            "manifests": dict[str, str],# contenido de archivos de manifiesto
            "readme_snippet": str,      # primeras 200 líneas del README
        }
        o None si el clone falla.
    """
    log = logger.bind(repo_url=repo_url, nodo="repo_analyzer")
    clone_url = _build_clone_url(repo_url)
    tmpdir = tempfile.mkdtemp(prefix="g2_repo_")

    try:
        log.info("repo_analyzer.CLONE_START", tmpdir=tmpdir)

        proc = await asyncio.create_subprocess_exec(
            "git", "clone", "--depth=1", "--single-branch", clone_url, tmpdir,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        _, stderr = await asyncio.wait_for(proc.communicate(), timeout=120)

        if proc.returncode != 0:
            log.warning(
                "repo_analyzer.CLONE_FAILED",
                returncode=proc.returncode,
                stderr=stderr.decode("utf-8", errors="replace")[:500],
            )
            return None

        root = Path(tmpdir)
        tree = _build_tree(root)
        manifests = _read_manifests(root)
        readme = _read_readme(root)

        log.info(
            "repo_analyzer.CLONE_OK",
            tree_lines=len(tree),
            manifests=list(manifests.keys()),
            readme_lines=readme.count("\n"),
        )

        return {
            "repo_url": repo_url,
            "tree": tree,
            "manifests": manifests,
            "readme_snippet": readme,
        }

    except asyncio.TimeoutError:
        log.warning("repo_analyzer.CLONE_TIMEOUT")
        return None
    except Exception as exc:
        log.warning("repo_analyzer.CLONE_ERROR", error=str(exc))
        return None
    finally:
        shutil.rmtree(tmpdir, ignore_errors=True)
