#!/usr/bin/env python3
"""
Reference derivation of standing at point of use.

Implements specs/standing-at-use-spec-v3.1.md:

  * derive_standing(use_request)  -> the section 5.2 procedure. Pure function:
    the same inputs always give the same standing.
  * attempt_use(use_request, write_receipt) -> one use attempt. Derives standing,
    builds the use receipt, writes it through the caller's `write_receipt`, and
    reports whether the artifact may be delivered. If the receipt cannot be
    written, nothing is delivered (section 6.2).

It is a clean-room reference. It reads only the three inputs the specification
names (the artifact hash, the sign-off record, the content lineage) and
references no model, corpus, storage engine, or product.

A use request looks like this:

    {
      "artifact":  {"content_hash": "..."},
      "sign_off":  {"sign_off_id": "...", "signed_content_hash": "...",
                    "recorded_time": "2026-11-20T14:00:00Z",
                    "signer": {"name": "...", "role": "..."}},
      "content_records": [
        {"record_id": "...", "content_hash": "...",
         "recorded_time": "...", "supersedes": null}
      ]
    }

`sign_off` may be null (nothing signed) and `content_records` may be null
(lineage unreadable). Both resolve to UNRESOLVED.

CLI:
    python derive_standing.py path/to/use-request.json
"""
from __future__ import annotations

import json
import sys
import uuid
from datetime import datetime, timezone
from typing import Callable, Optional

PRESERVED = "PRESERVED"
DEFEATED = "DEFEATED"
UNRESOLVED = "UNRESOLVED"

RECEIPT_VERSION = "3.1"
SOURCES_READ = ["CONTENT_LINEAGE"]

ACTION_DEFEATED = "Re-review the current content and record a new sign-off."
ACTION_UNRESOLVED = (
    "Restore or correct the evidence named in unresolved_reason, then request again."
)


def _parse_time(value) -> Optional[datetime]:
    """Parse an ISO 8601 timestamp that carries an offset. None if unreadable."""
    if not isinstance(value, str) or not value:
        return None
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None
    if parsed.tzinfo is None:
        return None
    return parsed


def _nonempty_str(value) -> bool:
    return isinstance(value, str) and bool(value)


def _unresolved(reason: str, considered: list[str]) -> dict:
    return {
        "standing": UNRESOLVED,
        "records_considered": considered,
        "defeating_record": None,
        "unresolved_reason": reason,
    }


def derive_standing(use_request: dict) -> dict:
    """
    Apply the section 5.2 procedure. Returns a dict with `standing`,
    `records_considered`, `defeating_record`, and `unresolved_reason`.

    Never raises on bad input: evidence that cannot be read is UNRESOLVED.
    """
    if not isinstance(use_request, dict):
        return _unresolved("use request is not readable", [])

    artifact = use_request.get("artifact")
    sign_off = use_request.get("sign_off")
    records = use_request.get("content_records")

    # Step 1: the sign-off record.
    if not isinstance(sign_off, dict):
        return _unresolved("no sign-off on record", [])
    if not _nonempty_str(sign_off.get("sign_off_id")):
        return _unresolved("sign-off record has no identifier", [])
    signed_hash = sign_off.get("signed_content_hash")
    if not _nonempty_str(signed_hash):
        return _unresolved("sign-off record has no signed content hash", [])
    if _parse_time(sign_off.get("recorded_time")) is None:
        return _unresolved("sign-off recorded time is unreadable", [])

    # Step 2: the lineage is present and readable.
    if not isinstance(records, list):
        return _unresolved("content lineage is unreadable", [])

    # Step 3: every lineage record is well formed and every link resolves.
    by_id: dict[str, dict] = {}
    for record in records:
        if not isinstance(record, dict):
            return _unresolved("content lineage holds a malformed record", [])
        record_id = record.get("record_id")
        if not _nonempty_str(record_id) or not _nonempty_str(record.get("content_hash")):
            return _unresolved("content lineage holds a malformed record", [])
        if _parse_time(record.get("recorded_time")) is None:
            return _unresolved(
                f"lineage record {record_id} has an unreadable recorded time", []
            )
        if record_id in by_id:
            return _unresolved(f"lineage record {record_id} appears more than once", [])
        by_id[record_id] = record
    considered = sorted(by_id)
    for record in by_id.values():
        parent = record.get("supersedes")
        if parent is None:
            continue
        if not _nonempty_str(parent) or parent not in by_id:
            return _unresolved(
                f"lineage record {record['record_id']} supersedes a record that is not in the lineage",
                considered,
            )

    # A lineage that loops back on itself cannot be read as an order of events.
    for record in by_id.values():
        seen = {record["record_id"]}
        current = record
        while current.get("supersedes") is not None:
            parent = current["supersedes"]
            if parent in seen:
                return _unresolved("content lineage contains a cycle", considered)
            seen.add(parent)
            current = by_id[parent]

    # Step 4: exactly one lineage record carries the signed content.
    signed = [r for r in by_id.values() if r["content_hash"] == signed_hash]
    if len(signed) != 1:
        reason = (
            "signed content hash matches no lineage record"
            if not signed
            else "signed content hash matches more than one lineage record"
        )
        return _unresolved(reason, considered)
    signed_id = signed[0]["record_id"]

    def descends_from_signed(record: dict) -> bool:
        current = record
        while current.get("supersedes") is not None:
            parent = current["supersedes"]
            if parent == signed_id:
                return True
            current = by_id[parent]
        return False

    def as_defeating(record: dict) -> dict:
        return {
            "record_id": record["record_id"],
            "content_hash": record["content_hash"],
            "recorded_time": record["recorded_time"],
        }

    # Step 5: the artifact is the content that was signed.
    artifact_hash = artifact.get("content_hash") if isinstance(artifact, dict) else None
    if not _nonempty_str(artifact_hash):
        return _unresolved("artifact content hash is missing", considered)
    if artifact_hash != signed_hash:
        matches = [r for r in by_id.values() if r["content_hash"] == artifact_hash]
        if len(matches) == 1 and descends_from_signed(matches[0]):
            return {
                "standing": DEFEATED,
                "records_considered": considered,
                "defeating_record": as_defeating(matches[0]),
                "unresolved_reason": None,
            }
        return _unresolved(
            "artifact is not the signed content and its lineage to the signed content cannot be established",
            considered,
        )

    # Step 6: nothing supersedes the signed record.
    successors = [r for r in by_id.values() if descends_from_signed(r)]
    if successors:
        earliest = min(
            successors, key=lambda r: (_parse_time(r["recorded_time"]), r["record_id"])
        )
        return {
            "standing": DEFEATED,
            "records_considered": considered,
            "defeating_record": as_defeating(earliest),
            "unresolved_reason": None,
        }

    # Step 7.
    return {
        "standing": PRESERVED,
        "records_considered": considered,
        "defeating_record": None,
        "unresolved_reason": None,
    }


def build_receipt(
    use_request: dict,
    derived: dict,
    *,
    receipt_id: Optional[str] = None,
    recorded_time: Optional[str] = None,
) -> dict:
    """Assemble the use receipt for one attempt from the derived standing."""
    standing = derived["standing"]
    artifact = use_request.get("artifact") if isinstance(use_request, dict) else None
    sign_off = use_request.get("sign_off") if isinstance(use_request, dict) else None

    artifact_hash = artifact.get("content_hash") if isinstance(artifact, dict) else None
    receipt_artifact = {
        "content_hash": artifact_hash if _nonempty_str(artifact_hash) else None
    }
    if isinstance(artifact, dict) and _nonempty_str(artifact.get("hash_algorithm")):
        receipt_artifact["hash_algorithm"] = artifact["hash_algorithm"]

    receipt_sign_off = None
    parent = None
    if (
        isinstance(sign_off, dict)
        and _nonempty_str(sign_off.get("sign_off_id"))
        and _nonempty_str(sign_off.get("signed_content_hash"))
    ):
        receipt_sign_off = {
            "sign_off_id": sign_off["sign_off_id"],
            "signed_content_hash": sign_off["signed_content_hash"],
        }
        signer = sign_off.get("signer")
        if isinstance(signer, dict):
            kept = {k: signer[k] for k in ("name", "role") if _nonempty_str(signer.get(k))}
            if kept:
                receipt_sign_off["signer"] = kept
        if _parse_time(sign_off.get("recorded_time")) is not None:
            receipt_sign_off["recorded_time"] = sign_off["recorded_time"]
        parent = sign_off["sign_off_id"]

    if standing == PRESERVED:
        receipt_type, action = "USE_SERVED", None
    elif standing == DEFEATED:
        receipt_type, action = "USE_REFUSED", ACTION_DEFEATED
    else:
        receipt_type, action = "USE_REFUSED", ACTION_UNRESOLVED

    return {
        "receipt_id": receipt_id or f"use-{uuid.uuid4()}",
        "receipt_version": RECEIPT_VERSION,
        "receipt_type": receipt_type,
        "standing": standing,
        "artifact": receipt_artifact,
        "sign_off": receipt_sign_off,
        "basis": {
            "records_considered": derived["records_considered"],
            "sources_read": list(SOURCES_READ),
            "defeating_record": derived["defeating_record"],
            "unresolved_reason": derived["unresolved_reason"],
        },
        "required_action": action,
        "parent_record_id": parent,
        "recorded_time": recorded_time
        or datetime.now(timezone.utc).isoformat(timespec="seconds"),
    }


def attempt_use(
    use_request: dict,
    write_receipt: Callable[[dict], None],
    *,
    receipt_id: Optional[str] = None,
    recorded_time: Optional[str] = None,
) -> dict:
    """
    One use attempt. Standing is derived fresh, the receipt is written, and only
    then is delivery allowed.

    Returns {"delivered": bool, "standing": str, "receipt": dict | None,
             "receipt_written": bool}.

    If `write_receipt` raises, nothing is delivered and `receipt` is None: an
    attempt that could not be recorded is never served.
    """
    derived = derive_standing(use_request)
    receipt = build_receipt(
        use_request, derived, receipt_id=receipt_id, recorded_time=recorded_time
    )
    try:
        write_receipt(receipt)
    except Exception:
        return {
            "delivered": False,
            "standing": derived["standing"],
            "receipt": None,
            "receipt_written": False,
        }
    return {
        "delivered": derived["standing"] == PRESERVED,
        "standing": derived["standing"],
        "receipt": receipt,
        "receipt_written": True,
    }


def main(argv=None) -> int:
    import argparse

    parser = argparse.ArgumentParser(
        description="Derive standing for a use request and print the use receipt."
    )
    parser.add_argument("use_request", help="path to a use-request JSON file")
    args = parser.parse_args(argv)

    with open(args.use_request) as fh:
        loaded = json.load(fh)
    use_request = loaded.get("use_request", loaded) if isinstance(loaded, dict) else loaded

    written: list[dict] = []
    outcome = attempt_use(use_request, written.append)
    print(json.dumps(outcome["receipt"], indent=2))
    print(
        f"\nstanding={outcome['standing']} delivered={outcome['delivered']}",
        file=sys.stderr,
    )
    return 0 if outcome["delivered"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
