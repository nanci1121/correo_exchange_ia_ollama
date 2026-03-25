"""Single-command local quality pipeline.

Steps:
1) Run unit tests.
2) Run Exchange smoke test through get_inbox.
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path


ROOT_DIR = Path(__file__).resolve().parent.parent


def run_unit_tests() -> None:
    print("[1/2] Running unit tests...")
    cmd = [sys.executable, "-m", "unittest", "discover", "-s", "tests", "-v"]
    result = subprocess.run(cmd, cwd=ROOT_DIR, check=False)
    if result.returncode != 0:
        raise SystemExit(result.returncode)


def run_exchange_smoke(
    max_items: int,
    expected_count: int | None,
    min_count: int | None,
) -> None:
    print(f"[2/2] Running Exchange smoke test with get_inbox({max_items})...")

    sys.path.insert(0, str(ROOT_DIR))
    from mcp_server.exchange_mcp import get_inbox  # pylint: disable=import-outside-toplevel

    raw = get_inbox(max_items)
    payload = json.loads(raw)

    if isinstance(payload, dict) and payload.get("error"):
        print(f"Smoke test failed: {payload['error']}")
        raise SystemExit(1)

    if not isinstance(payload, list):
        print("Smoke test failed: unexpected payload type")
        raise SystemExit(1)

    actual_count = len(payload)
    if expected_count is not None and actual_count != expected_count:
        print(
            f"Smoke test failed: expected {expected_count} emails, got {actual_count}."
        )
        raise SystemExit(1)

    if min_count is not None and actual_count < min_count:
        print(
            f"Smoke test failed: expected at least {min_count} emails, got {actual_count}."
        )
        raise SystemExit(1)

    print(f"Smoke test OK: COUNT={actual_count}")


def run_web_health_smoke() -> None:
    print("[3/3] Running web API health smoke test...")
    sys.path.insert(0, str(ROOT_DIR))
    from app.web_server import health  # pylint: disable=import-outside-toplevel

    payload = health()
    if not isinstance(payload, dict) or payload.get("ok") is not True:
        print("Web health smoke failed")
        raise SystemExit(1)
    print("Web health smoke OK")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run local quality pipeline.")
    parser.add_argument("--inbox-items", type=int, default=32, help="Items requested from get_inbox.")
    parser.add_argument(
        "--expected-count",
        type=int,
        default=None,
        help="Expected result length for smoke test.",
    )
    parser.add_argument(
        "--min-count",
        type=int,
        default=None,
        help="Minimum accepted result length for smoke test.",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()

    if args.expected_count is not None and args.min_count is not None:
        print("Use only one validation mode: --expected-count or --min-count.")
        return 2

    if args.expected_count is None and args.min_count is None:
        args.min_count = 1

    run_unit_tests()
    run_exchange_smoke(args.inbox_items, args.expected_count, args.min_count)
    run_web_health_smoke()
    print("Quality pipeline OK")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
