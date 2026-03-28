"""
Standalone SAP GUI scripting diagnostic.

Usage examples:
  python tools/sap_session_diag.py
  python tools/sap_session_diag.py --connection "HP1 Test Server"
  python tools/sap_session_diag.py --connection "HP1 Test Server" --watch 60
"""

from __future__ import annotations

import argparse
import sys
import time
from datetime import datetime
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))


from src.core.sap_utils import (  # noqa: E402
    connection_matches,
    describe_application,
    find_matching_connection,
    find_matching_session,
    get_running_application,
)


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Inspect SAP GUI scripting connections and sessions."
    )
    parser.add_argument(
        "--connection",
        help="Exact SAP Logon entry name to focus on, for example 'HP1 Test Server'.",
    )
    parser.add_argument(
        "--sid",
        help="Optional SID to help match the selected connection, for example 'HP1'.",
    )
    parser.add_argument(
        "--server",
        help=(
            "Optional host:port to help match the selected connection, "
            "for example '10.25.158.121:3201'."
        ),
    )
    parser.add_argument(
        "--watch",
        type=int,
        default=0,
        help="Keep polling for this many seconds.",
    )
    parser.add_argument(
        "--interval",
        type=float,
        default=3.0,
        help="Polling interval in seconds when --watch is used.",
    )
    return parser


def _selected_target(args: argparse.Namespace) -> dict | None:
    if not any([args.connection, args.sid, args.server]):
        return None
    return {
        "name": args.connection or "",
        "sid": args.sid or "",
        "server": args.server or "",
    }


def _print_connection_block(diag: dict) -> None:
    print(f"  Connection #{diag.get('index', '?')}")
    print(f"    Description      : {diag.get('description', '') or '<empty>'}")
    print(f"    DisabledByServer : {diag.get('disabled_by_server')}")
    print(f"    Session Count    : {diag.get('session_count')}")
    print(f"    ConnectionString : {diag.get('connection_string', '') or '<empty>'}")

    sessions = diag.get("sessions", [])
    if not sessions:
        print("    Sessions         : <none>")
        return

    for session in sessions:
        print(f"    Session #{session.get('index', '?')}")
        print(f"      User         : {session.get('user') or '<blank>'}")
        print(f"      SystemName   : {session.get('system_name') or '<blank>'}")
        print(f"      Transaction  : {session.get('transaction') or '<blank>'}")
        print(f"      Ready        : {session.get('ready')}")
        print(f"      Login Screen : {session.get('login_screen')}")


def _run_once(args: argparse.Namespace) -> int:
    import pythoncom
    import win32com.client

    target = _selected_target(args)

    pythoncom.CoInitialize()
    try:
        app = get_running_application(win32com.client)
        print(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] SAP GUI scripting diagnostic")

        if not app:
            print("SAPGUI status        : not available")
            print(
                "Meaning              : "
                "the global SAP GUI scripting engine "
                "is not reachable in this process."
            )
            return 1

        diagnostics = describe_application(app)
        print("SAPGUI status        : available")
        print(f"Connection count     : {len(diagnostics)}")

        if target:
            print(
                "Target               : "
                f"name={target.get('name') or '<blank>'}, "
                f"sid={target.get('sid') or '<blank>'}, "
                f"server={target.get('server') or '<blank>'}"
            )

            matching_connection = find_matching_connection(app, target)
            print(f"Matching connection  : {'yes' if matching_connection else 'no'}")
            if matching_connection:
                try:
                    matched = connection_matches(matching_connection, target)
                except Exception:
                    matched = False
                print(f"Connection matches   : {matched}")

            session, user = find_matching_session(
                app,
                target,
                require_user=True,
                allow_ready_session_without_user=True,
            )
            print(f"Matching ready session : {'yes' if session else 'no'}")
            print(f"Session user           : {user or '<blank>'}")

        if not diagnostics:
            print("Connections          : <none>")
            return 0

        print()
        for diag in diagnostics:
            _print_connection_block(diag)
            print()

        return 0
    finally:
        pythoncom.CoUninitialize()


def main() -> int:
    parser = _build_parser()
    args = parser.parse_args()

    if args.watch < 0:
        parser.error("--watch must be zero or greater")
    if args.interval <= 0:
        parser.error("--interval must be greater than zero")

    if args.watch == 0:
        return _run_once(args)

    deadline = time.time() + args.watch
    rc = 0
    while True:
        rc = _run_once(args)
        if time.time() >= deadline:
            return rc
        time.sleep(args.interval)
        print("-" * 72)


if __name__ == "__main__":
    raise SystemExit(main())
