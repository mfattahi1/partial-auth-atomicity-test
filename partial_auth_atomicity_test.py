#!/usr/bin/env python3
"""
Partial-authentication atomicity test harness.

Purpose:
1) perform only the first step of a multi-step authentication flow;
2) stop before ownership / proof-of-possession verification;
3) probe a privileged UDS service;
4) record whether privilege was granted prematurely.

The public version intentionally excludes OEM-specific authentication logic,
certificates, ECU identifiers, and raw captures from the original lab setup.
"""

import argparse
import importlib
import os
from time import strftime
from typing import Optional

from typing import Any

from utils.connection_utils import get_connection
from utils.logger import Logger


def parse_int(x: str) -> int:
    x = x.strip().lower()
    return int(x, 16) if x.startswith("0x") else int(x)


def mk_logger(name: str) -> Logger:
    os.makedirs("logs", exist_ok=True)
    os.makedirs(os.path.join("logs", name), exist_ok=True)
    try:
        return Logger(logfile="auto", script=name)
    except Exception:
        fname = f"{strftime('%Y-%m-%d_%H-%M-%S')}.log"
        fpath = os.path.join("logs", name, fname)
        return Logger(logfile=fpath, script=name)


def log_event(log: Logger, state: str, action: str, req: str, resp: str, result: str) -> None:
    try:
        log.log(state=state, action=action, req=req, resp=resp, result=result)
    except TypeError:
        log.log(state, action, req, resp, result)


def emit(log: Logger, state: str, action: str, req: str = "", resp: str = "", result: str = "") -> None:
    print(f"{state} | {action} | REQ: {req} | RESP: {resp} | RESULT: {result}")
    log_event(log, state, action, req, resp, result)


def load_auth_adapter(module_name: str):
    """Load a public-safe authentication adapter.

    The adapter must expose:
        perform_partial_auth_step(client, log) -> str | None
    """
    module = importlib.import_module(module_name)
    if not hasattr(module, "perform_partial_auth_step"):
        raise AttributeError(
            f"Adapter '{module_name}' must define perform_partial_auth_step(client, log)"
        )
    return module


def partial_auth_step1(client: Any, log: Logger, adapter_module: str) -> Optional[str]:
    """Perform ONLY the first authentication step and stop."""
    emit(log, "AUTH", "Step1: begin partial authentication", result="START")
    adapter = load_auth_adapter(adapter_module)
    result = adapter.perform_partial_auth_step(client, log)
    emit(log, "AUTH", "Step1: partial authentication stopped before completion", result="DONE")
    return result


def try_ecureset(client: Any, log: Logger, execute: bool = False) -> str:
    """Privileged probe using ECUReset (0x11 0x01).

    By default this is a dry run. Use --execute-reset only in an authorized lab.
    """
    req_hex = "11 01"
    if not execute:
        emit(
            log,
            "TEST",
            "ECUReset after partial auth",
            req=req_hex,
            result="DRY_RUN (not transmitted)",
        )
        return "DRY_RUN"

    emit(log, "TEST", "ECUReset after partial auth", req=req_hex, result="START")

    try:
        from udsoncan import services, NegativeResponseException
        req_obj = services.ECUReset.make_request(reset_type=0x01)
        resp = client.send_request(req_obj).original_payload
        emit(log, "TEST", "ECUReset after partial auth", req=req_hex, resp=resp.hex(), result="POSITIVE")
        return "POSITIVE"
    except NegativeResponseException as e:
        result = f"NEGATIVE: {e.response.code_name} (0x{e.response.code:02X})"
        emit(log, "TEST", "ECUReset after partial auth", req=req_hex, resp=result, result="NEGATIVE")
        return result
    except Exception as e:
        result = f"ERROR: {type(e).__name__}: {e}"
        emit(log, "TEST", "ECUReset after partial auth", req=req_hex, resp=result, result="ERROR")
        return result


def interpret_atomicity(probe_result: str) -> str:
    if probe_result.startswith("NEGATIVE"):
        return "PASS: partial authentication did not grant the tested privilege."
    if probe_result == "POSITIVE":
        return "REVIEW: privileged service became accessible after incomplete authentication."
    if probe_result == "DRY_RUN":
        return "NOT_EXECUTED: run in an authorized lab with --execute-reset to evaluate atomicity."
    return "INCONCLUSIVE: probe did not produce a definitive access-control result."


def main() -> None:
    ap = argparse.ArgumentParser(
        description="Check whether an incomplete authentication sequence changes access to a privileged UDS service."
    )
    ap.add_argument("--name", default="partial_auth_atomicity_test", help="Log folder name: logs/<name>/...")
    ap.add_argument("--channel", default="can0")
    ap.add_argument("--tx", help="Tester-to-ECU CAN/ISO-TP identifier, e.g. 0x123")
    ap.add_argument("--rx", help="ECU-to-tester CAN/ISO-TP identifier, e.g. 0x456")
    ap.add_argument(
        "--auth-adapter",
        default="auth_adapters.mock_adapter",
        help="Python module implementing perform_partial_auth_step(client, log)",
    )
    ap.add_argument(
        "--execute-reset",
        action="store_true",
        help="Actually transmit ECUReset after the partial auth step (authorized lab use only)",
    )
    args = ap.parse_args()

    log = mk_logger(args.name)
    emit(log, "INIT", f"Start {args.name}", result="OK")

    # Mock adapter works without transport. Real adapters need explicit IDs.
    using_mock = args.auth_adapter == "auth_adapters.mock_adapter"
    if using_mock and not args.execute_reset:
        partial_auth_step1(None, log, args.auth_adapter)
        result = "DRY_RUN"
        emit(log, "TEST", "ECUReset after partial auth", req="11 01", result="DRY_RUN (not transmitted)")
        emit(log, "CONCLUSION", "Partial-auth atomicity check", result=interpret_atomicity(result))
        return

    if not args.tx or not args.rx:
        ap.error("--tx and --rx are required for live lab execution")

    txid = parse_int(args.tx)
    rxid = parse_int(args.rx)
    emit(log, "INIT", "Connection params", req=f"channel={args.channel} tx=0x{txid:X} rx=0x{rxid:X}", result="OK")

    from udsoncan.client import Client
    from udsoncan import InvalidResponseException, UnexpectedResponseException

    conn, bus, stack = get_connection(channel=args.channel, txid=txid, rxid=rxid, fd=True)

    try:
        with Client(conn, request_timeout=5, config={"p2_timeout": 300, "p2_star_timeout": 4500}) as client:
            partial_auth_step1(client, log, args.auth_adapter)
            probe_result = try_ecureset(client, log, execute=args.execute_reset)
            emit(log, "CONCLUSION", "Partial-auth atomicity check", result=interpret_atomicity(probe_result))
    except (InvalidResponseException, UnexpectedResponseException) as e:
        emit(log, "ERROR", "UDS response error", resp=str(e), result="FAIL")
    finally:
        try:
            stack.stop()
        except Exception:
            pass
        try:
            bus.shutdown()
        except Exception:
            pass
        emit(log, "END", f"End {args.name}", result="DONE")


if __name__ == "__main__":
    main()
