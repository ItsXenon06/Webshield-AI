
from __future__ import annotations

import argparse
import json
import sys

from collections import Counter
from pathlib import Path

# Resolve project directories.
PROJECT_ROOT = Path(__file__).resolve().parents[2]

BOT_DETECTION_DIR = (
    PROJECT_ROOT / "security-gateway" / "bot-detection"
)

# Allow reuse of the G10 Nginx log parser.
sys.path.insert(0, str(BOT_DETECTION_DIR))

from access_log_adapter import read_access_events
from modsecurity_adapter import read_modsecurity_events
from normalizer import (
    merge_events,
    serialize_events,
    validate_serialized_events,
)


DEFAULT_ACCESS_LOG = (
    PROJECT_ROOT / "security-gateway" / "logs" / "nginx" / "access.log"
)

DEFAULT_AUDIT_LOG = (
    PROJECT_ROOT
    / "security-gateway"
    / "logs"
    / "modsecurity"
    / "audit"
    / "audit.log"
)

DEFAULT_OUTPUT = (
    PROJECT_ROOT
    / "security-gateway"
    / "log-adapter"
    / "output"
    / "security_events.json"
)


def main() -> int:
    parser = argparse.ArgumentParser(
        description="WebShield AI - Unified Log Adapter"
    )

    parser.add_argument(
        "--access-log",
        type=Path,
        default=DEFAULT_ACCESS_LOG,
        help="Path to Nginx Access Log",
    )

    parser.add_argument(
        "--audit-log",
        type=Path,
        default=DEFAULT_AUDIT_LOG,
        help="Path to ModSecurity Audit Log",
    )

    parser.add_argument(
        "--output",
        type=Path,
        default=DEFAULT_OUTPUT,
        help="Output normalized JSON file",
    )

    args = parser.parse_args()

    try:
        print("[1/5] Reading Nginx Access Log...")
        access_events = read_access_events(args.access_log)

        print("[2/5] Reading ModSecurity Audit Log...")
        modsecurity_events = read_modsecurity_events(args.audit_log)

        print("[3/5] Merging and sorting events...")
        events = merge_events(
            access_events,
            modsecurity_events,
        )

        print("[4/5] Serializing and validating JSON...")
        serialized = serialize_events(events)
        validated_count = validate_serialized_events(serialized)

        if validated_count != len(events):
            raise ValueError("JSON event count mismatch")

        print("[5/5] Writing output...")
        args.output.parent.mkdir(
            parents=True,
            exist_ok=True,
        )

        args.output.write_text(
            serialized + "\n",
            encoding="utf-8",
        )

        source_counts = Counter(
            event.event_source for event in events
        )

        type_counts = Counter(
            event.event_type for event in events
        )

        print("\n" + "=" * 55)
        print("WEBSHIELD AI - LOG ADAPTER REPORT")
        print("=" * 55)
        print(f"Nginx events       : {len(access_events)}")
        print(f"ModSecurity events : {len(modsecurity_events)}")
        print(f"Total events       : {len(events)}")
        print(f"Validated events   : {validated_count}")

        print("\nEvent sources:")
        for source, count in sorted(source_counts.items()):
            print(f"  {source}: {count}")

        print("\nEvent types:")
        for event_type, count in sorted(type_counts.items()):
            print(f"  {event_type}: {count}")

        print(f"\nOutput file: {args.output}")
        print("Status: SUCCESS")

    except (OSError, ValueError, json.JSONDecodeError) as exc:
        print(f"Log Adapter error: {exc}", file=sys.stderr)
        return 1

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
