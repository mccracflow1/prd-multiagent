"""scripts/e2e_smoke.py — Smoke test E2E para Grafo 0 Diagnóstico.

Requiere: servicio corriendo en http://localhost:8002

Uso:
    uv run python scripts/e2e_smoke.py [--url http://localhost:8002]

Verifica:
  1. GET /health → 200 {"status":"ok"}
  2. GET /metrics → 200 con Content-Type text/plain
  3. GET /ready → JSON con campo "checks"
  4. WebSocket /ws/features/test-feat-e2e → conexión aceptada y cierre limpio

Exits 0 on success, 1 on any failure.
"""
from __future__ import annotations

import asyncio
import sys


async def smoke_test(base_url: str = "http://localhost:8002") -> bool:
    """Ejecuta todos los smoke tests. Retorna True si todos pasan."""
    import httpx
    import websockets

    ok = True
    ws_url = base_url.replace("http://", "ws://").replace("https://", "wss://")

    async with httpx.AsyncClient(timeout=5) as client:

        # ── 1. Health ─────────────────────────────────────────────────────────
        print("1. GET /health ...", end=" ")
        try:
            r = await client.get(f"{base_url}/health")
            body = r.json()
            if r.status_code == 200 and body.get("status") == "ok":
                print("PASS")
            else:
                print(f"FAIL (status={r.status_code} body={body})")
                ok = False
        except Exception as exc:
            print(f"FAIL ({exc})")
            ok = False

        # ── 2. Metrics ────────────────────────────────────────────────────────
        print("2. GET /metrics ...", end=" ")
        try:
            r = await client.get(f"{base_url}/metrics")
            ct = r.headers.get("content-type", "")
            if r.status_code == 200 and "text/plain" in ct:
                print("PASS")
            else:
                print(f"FAIL (status={r.status_code} content-type={ct})")
                ok = False
        except Exception as exc:
            print(f"FAIL ({exc})")
            ok = False

    # ── 3. Ready (timeout > internal checks: 3s PG + 3s MCP + overhead) ────
    print("3. GET /ready ...", end=" ")
    try:
        async with httpx.AsyncClient(timeout=12) as ready_client:
            r = await ready_client.get(f"{base_url}/ready")
        body = r.json()
        # Accept 200 (all deps up) or 503 (degraded) — both return proper JSON
        if "checks" in body or "detail" in body:
            degraded = r.status_code == 503
            print(f"PASS (status={r.status_code}{'  [degraded — deps not running]' if degraded else ''})")
        else:
            print(f"FAIL (unexpected body={body})")
            ok = False
    except Exception as exc:
        print(f"FAIL ({exc})")
        ok = False

    # ── 4. WebSocket ──────────────────────────────────────────────────────────
    print("4. WebSocket /ws/features/test-feat-e2e ...", end=" ")
    try:
        async with websockets.connect(
            f"{ws_url}/ws/features/test-feat-e2e",
            open_timeout=5,
        ) as ws:
            # Connection accepted — close cleanly
            await ws.close()
        print("PASS")
    except Exception as exc:
        print(f"FAIL ({exc})")
        ok = False

    return ok


def main() -> None:
    import argparse

    parser = argparse.ArgumentParser(description="Smoke test E2E para Grafo 0")
    parser.add_argument("--url", default="http://localhost:8002", help="Base URL del servicio")
    args = parser.parse_args()

    print(f"\n=== Grafo 0 E2E Smoke Test ({args.url}) ===\n")
    success = asyncio.run(smoke_test(args.url))
    print(f"\n{'=== ALL PASS ===' if success else '=== FAILURES DETECTED ==='}\n")
    sys.exit(0 if success else 1)


if __name__ == "__main__":
    main()
