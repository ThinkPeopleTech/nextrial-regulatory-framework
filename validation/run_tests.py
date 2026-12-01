#!/usr/bin/env python3
"""
Reference test runner for the proof-certificate conformance harness.

Each fixture in fixtures/ is a wrapper:

    {
      "_fixture": "<name>",
      "_expect": "PASS" | "REJECT",
      "_exercises": "<what this fixture tests>",
      "certificate": { ... a claimed proof certificate ... }
    }

The runner checks each fixture's certificate with validate.check_certificate and
compares the actual outcome (CONFORMS -> PASS, NON-CONFORMING -> REJECT) against
the declared expectation. It prints a per-fixture line with a stated reason for
every rejection, then a summary. Exit code is non-zero if any fixture's actual
outcome disagrees with its expectation.

From v3.1 it also runs the standing fixtures in fixtures/standing/
(specs/standing-at-use-spec-v3.1.md). These come in two kinds:

    "_kind": "derivation"  a use request. The runner makes one use attempt with
                           the reference derivation, then checks the standing,
                           whether anything was delivered, and that the receipt
                           written conforms.
    "_kind": "receipt"     a claimed use receipt, checked like a certificate.

Usage:
    python run_tests.py --all
    python run_tests.py fixtures/invalid-certificate-missing-id.json
"""
from __future__ import annotations

import argparse
import glob
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
FIXTURES = os.path.join(HERE, "fixtures")

STANDING_FIXTURES = os.path.join(FIXTURES, "standing")
REFERENCE = os.path.join(os.path.dirname(HERE), "reference")

sys.path.insert(0, HERE)
sys.path.insert(0, REFERENCE)
from validate import check_certificate, check_use_receipt  # noqa: E402
from derive_standing import attempt_use  # noqa: E402


def run_fixture(path: str) -> tuple[bool, str]:
    with open(path) as fh:
        wrapper = json.load(fh)
    name = wrapper.get("_fixture", os.path.basename(path))
    expect = wrapper["_expect"]
    cert = wrapper["certificate"]
    ok, reasons = check_certificate(cert)
    actual = "PASS" if ok else "REJECT"
    agree = actual == expect
    reason = "" if ok else reasons[0]
    status = "ok " if agree else "XX "
    line = f"[{status}] {name:<42} expect={expect:<6} actual={actual:<6}"
    if reason:
        line += f"  reason: {reason}"
    print(line)
    return agree, name


def run_standing_fixture(path: str) -> tuple[bool, str]:
    with open(path) as fh:
        wrapper = json.load(fh)
    name = wrapper.get("_fixture", os.path.basename(path))

    if wrapper["_kind"] == "receipt":
        expect = wrapper["_expect"]
        ok, reasons = check_use_receipt(wrapper["receipt"])
        actual = "PASS" if ok else "REJECT"
        agree = actual == expect
        detail = "" if ok else f"  reason: {reasons[0]}"
        status = "ok " if agree else "XX "
        print(f"[{status}] {name:<50} expect={expect:<6} actual={actual:<6}{detail}")
        return agree, name

    # A derivation fixture: make one use attempt against an in-memory receipt store.
    store: list[dict] = []

    def write_receipt(receipt: dict) -> None:
        if wrapper.get("_receipt_write_fails"):
            raise OSError("receipt store unavailable")
        store.append(receipt)

    outcome = attempt_use(wrapper["use_request"], write_receipt)
    problems: list[str] = []
    if outcome["standing"] != wrapper["_expect_standing"]:
        problems.append(
            f"standing {outcome['standing']} != {wrapper['_expect_standing']}"
        )
    if outcome["delivered"] != wrapper["_expect_delivered"]:
        problems.append(
            f"delivered {outcome['delivered']} != {wrapper['_expect_delivered']}"
        )
    if wrapper.get("_receipt_write_fails"):
        if store or outcome["receipt"] is not None:
            problems.append("a receipt exists although the store was unavailable")
    else:
        if len(store) != 1:
            problems.append(f"{len(store)} receipts written, expected exactly 1")
        else:
            ok, reasons = check_use_receipt(store[0])
            if not ok:
                problems.append(f"receipt non-conforming: {reasons[0]}")
            if outcome["delivered"] and store[0]["receipt_type"] != "USE_SERVED":
                problems.append("delivered without a USE_SERVED receipt")
            want = wrapper.get("_expect_defeating_record")
            got = (store[0]["basis"]["defeating_record"] or {}).get("record_id")
            if want is not None and got != want:
                problems.append(f"defeating record {got} != {want}")

    agree = not problems
    status = "ok " if agree else "XX "
    line = (
        f"[{status}] {name:<50} standing={outcome['standing']:<10} "
        f"delivered={str(outcome['delivered']):<5}"
    )
    if problems:
        line += "  problem: " + "; ".join(problems)
    print(line)
    return agree, name


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Run the conformance fixtures.")
    parser.add_argument("--all", action="store_true", help="run every fixture")
    parser.add_argument("paths", nargs="*", help="specific fixture files")
    args = parser.parse_args(argv)

    if args.all or not args.paths:
        paths = sorted(glob.glob(os.path.join(FIXTURES, "*.json")))
        standing_paths = sorted(glob.glob(os.path.join(STANDING_FIXTURES, "*.json")))
    else:
        standing_dir = os.path.abspath(STANDING_FIXTURES)
        paths, standing_paths = [], []
        for path in args.paths:
            in_standing = os.path.dirname(os.path.abspath(path)) == standing_dir
            (standing_paths if in_standing else paths).append(path)

    passed = 0
    failed_names = []
    if paths:
        print(f"Running {len(paths)} fixtures against the proof-certificate conformance checker\n")
    for path in paths:
        agree, name = run_fixture(path)
        if agree:
            passed += 1
        else:
            failed_names.append(name)

    if standing_paths:
        print(f"\nRunning {len(standing_paths)} standing-at-use fixtures\n")
    for path in standing_paths:
        agree, name = run_standing_fixture(path)
        if agree:
            passed += 1
        else:
            failed_names.append(name)

    total = len(paths) + len(standing_paths)
    print(f"\nSummary: {passed}/{total} fixtures matched their expected outcome")
    if failed_names:
        print("Mismatched fixtures: " + ", ".join(failed_names))
        return 1
    print("ALL FIXTURES MATCHED EXPECTED OUTCOMES")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
