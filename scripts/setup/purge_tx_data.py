"""Remove the TX data left in Firestore after TX was dropped from the product.

Maritime law forbids keying the radio, so TX is gone from every client and the
API. This one-off deletes the TX job collections and strips the TX/PTT fields
from Station records and plans. operator_audit keeps its tx.* events as history.
"""

from __future__ import annotations

import argparse
import os

from google.cloud import firestore

TX_COLLECTIONS = ("station_tx_jobs", "station_tx_counters", "station_tx_state")
STATION_TX_FIELDS = (
    "tx_state",
    "tx_job_id",
    "active_tx_audio_device_id",
    "tx_error",
    "ptt_mode",
    "ptt_ready",
    "ptt_error",
)
PLAN_TX_FIELDS = ("tx_max_recording_seconds",)


def station_tx_fields(data: dict) -> list[str]:
    """Field paths to delete from a station registry doc or user projection."""
    fields = [name for name in STATION_TX_FIELDS if name in data]
    if "tx_audio_device_id" in (data.get("desired_state") or {}):
        fields.append("desired_state.tx_audio_device_id")
    return fields


def plan_tx_fields(data: dict) -> list[str]:
    return [name for name in PLAN_TX_FIELDS if name in data]


def _is_user_station(reference) -> bool:
    owner = reference.parent.parent
    return owner is not None and owner.parent.id == "users"


def main() -> int:
    parser = argparse.ArgumentParser(description="Delete TX data left in Firestore after TX removal")
    parser.add_argument("--project", default=os.getenv("GOOGLE_CLOUD_PROJECT", ""))
    parser.add_argument("--apply", action="store_true", help="Write changes. Without this flag the command is dry-run.")
    args = parser.parse_args()
    if not args.project:
        parser.error("Set --project or GOOGLE_CLOUD_PROJECT")

    db = firestore.Client(project=args.project)
    deletions = []
    for name in TX_COLLECTIONS:
        refs = [snapshot.reference for snapshot in db.collection(name).stream()]
        print(f"{name}: {len(refs)} documents to delete")
        deletions.extend(refs)

    updates = []
    sources = [
        ("station_registry", db.collection("station_registry").stream(), station_tx_fields),
        ("users/*/stations", (
            snapshot for snapshot in db.collection_group("stations").stream()
            if _is_user_station(snapshot.reference)
        ), station_tx_fields),
        ("plans", db.collection("plans").stream(), plan_tx_fields),
    ]
    for label, snapshots, pick in sources:
        count = 0
        for snapshot in snapshots:
            fields = pick(snapshot.to_dict() or {})
            if fields:
                updates.append((snapshot.reference, {field: firestore.DELETE_FIELD for field in fields}))
                count += 1
        print(f"{label}: {count} documents with TX fields")

    if not args.apply:
        print("Dry-run only. Run again with --apply to write changes.")
        return 0

    operations = [("delete", ref, None) for ref in deletions] + [("update", ref, data) for ref, data in updates]
    for start in range(0, len(operations), 400):
        batch = db.batch()
        for kind, reference, data in operations[start:start + 400]:
            if kind == "delete":
                batch.delete(reference)
            else:
                batch.update(reference, data)
        batch.commit()
    print("TX data purge complete.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
