"""Run a set of update offers through the policy and print the decisions.

Every row is a pure function call: no network, no device state, no clock. The
sizes are made up for the example.

Run with:  python examples/demo.py
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from ota_policy import UpdatePolicy, Version, decide

DEFAULT = UpdatePolicy()
STRICT_SIZE = UpdatePolicy(max_image_bytes=1_048_576)
ALLOW_PRERELEASE = UpdatePolicy(allow_prerelease=True)
ALLOW_DOWNGRADE = UpdatePolicy(allow_downgrade=True)

# (current, offered, policy, policy label, image bytes, free bytes)
CASES = [
    ("1.4.2", "1.4.2", DEFAULT, "default", None, None),
    ("1.4.2", "1.5.0", DEFAULT, "default", None, None),
    ("1.4.2", "1.4.3-rc1", DEFAULT, "default", None, None),
    ("1.4.2", "1.4.3-rc1", ALLOW_PRERELEASE, "allow_prerelease", None, None),
    ("1.5.0", "1.4.9", DEFAULT, "default", None, None),
    ("1.5.0", "1.4.9", ALLOW_DOWNGRADE, "allow_downgrade", None, None),
    ("1.4.2", "1.6.0", STRICT_SIZE, "max 1 MiB", 1_400_000, None),
    ("1.4.2", "1.4.3", DEFAULT, "default", 900_000, 850_000),
    ("1.4.2", "1.4.3", DEFAULT, "default", 900_000, 950_000),
]


def fmt_size(value):
    return "-" if value is None else "%d KiB" % (value // 1024)


def main():
    print("OTA update decisions")
    print()
    print(
        "  current  offered      policy            image     free      decision  reason"
    )
    for current, offered, policy, label, image, free in CASES:
        decision = decide(
            Version.parse(current),
            Version.parse(offered),
            policy,
            image_bytes=image,
            free_bytes=free,
        )
        print(
            "  %-8s %-12s %-17s %-9s %-9s %-9s %s"
            % (
                current,
                offered,
                label,
                fmt_size(image),
                fmt_size(free),
                "update" if decision.update else "keep",
                decision.reason,
            )
        )
    print()

    print("Why the prerelease case is refused by default")
    decision = decide(Version.parse("1.4.2"), Version.parse("1.4.3-rc1"))
    print("  %s" % decision)
    print("  the same offer with allow_prerelease=True:")
    print(
        "  %s"
        % decide(
            Version.parse("1.4.2"),
            Version.parse("1.4.3-rc1"),
            UpdatePolicy(allow_prerelease=True),
        )
    )
    print()

    print("Version ordering")
    raw = ["1.4.2", "1.4.2-rc1", "1.4.10", "1.4.2+build3", "1.4.2-rc2"]
    ordered = sorted(Version.parse(v) for v in raw)
    print("  sorted: %s" % " < ".join(str(v) for v in ordered))


if __name__ == "__main__":
    main()
