# ota-update-policy

Version comparison and an explicit update decision for OTA firmware, in pure Python.

The part of an OTA client that people get wrong is not the download. It is the
decision: is this offer newer, is it a prerelease, is it a downgrade someone is
trying to push, does the image fit. This package turns that into one pure
function that returns a reason code, so the device can log why it stayed on the
old firmware and a test can pin the answer.

No network, no flash access, no dependencies.

## What is in the box

| Module | Purpose |
| --- | --- |
| `ota_policy/version.py` | `Version`: parse `MAJOR.MINOR.PATCH[-prerelease][+build]`, order, compare |
| `ota_policy/policy.py` | `UpdatePolicy`, `Decision`, `decide` |

## Quick start

```python
from ota_policy import UpdatePolicy, Version, decide

current = Version.parse("1.4.2")
offered = Version.parse("1.5.0")

decision = decide(current, offered, UpdatePolicy(max_image_bytes=1_048_576))
print(decision)                 # update (1.4.2 -> 1.5.0): newer_version
print(decision.update)          # True

blocked = decide(current, Version.parse("1.4.3-rc1"))
print(blocked)                  # keep (1.4.2 -> 1.4.3-rc1): prerelease_blocked
```

## Version ordering

`MAJOR.MINOR.PATCH`, with an optional `-prerelease` label and an optional build
number written `+17` or `+build17`.

1. major, minor, patch compare numerically, so `1.4.10` is newer than `1.4.2`;
2. a prerelease sorts before the release of the same version, so `1.4.2-rc1`
   is older than `1.4.2`;
3. prerelease labels compare as text, so `rc2` is newer than `rc1`;
4. the build number breaks any remaining tie.

Anything that does not match that shape is rejected at parse time, including
`v1.2.3`, `1.2` and `1.2.3+abc`. A version string that cannot be read is a
reason to stop, not to guess.

## The decision

`decide(current, candidate, policy, image_bytes=None, free_bytes=None)` checks,
in this order, and the first check that settles it wins:

| Reason | Meaning |
| --- | --- |
| `up_to_date` | the offered version is the one already running |
| `downgrade_blocked` | older than what is running, and the policy does not allow downgrades |
| `downgrade_allowed` | older, but the policy allows it |
| `prerelease_blocked` | a prerelease, and the policy does not accept prereleases |
| `image_too_large` | bigger than `max_image_bytes` |
| `insufficient_space` | bigger than the free space the caller reported |
| `newer_version` | newer, acceptable, and it fits |

`UpdatePolicy(allow_downgrade=False, allow_prerelease=False, max_image_bytes=None)`
is the default, which refuses downgrades and prereleases and skips the size
checks when no limit or no size is known.

## Example output

`python examples/demo.py`:

```
OTA update decisions

  current  offered      policy            image     free      decision  reason
  1.4.2    1.4.2        default           -         -         keep      up_to_date
  1.4.2    1.5.0        default           -         -         update    newer_version
  1.4.2    1.4.3-rc1    default           -         -         keep      prerelease_blocked
  1.4.2    1.4.3-rc1    allow_prerelease  -         -         update    newer_version
  1.5.0    1.4.9        default           -         -         keep      downgrade_blocked
  1.5.0    1.4.9        allow_downgrade   -         -         update    downgrade_allowed
  1.4.2    1.6.0        max 1 MiB         1367 KiB  -         keep      image_too_large
  1.4.2    1.4.3        default           878 KiB   830 KiB   keep      insufficient_space
  1.4.2    1.4.3        default           878 KiB   927 KiB   update    newer_version

Why the prerelease case is refused by default
  keep (1.4.2 -> 1.4.3-rc1): prerelease_blocked
  the same offer with allow_prerelease=True:
  update (1.4.2 -> 1.4.3-rc1): newer_version

Version ordering
  sorted: 1.4.2-rc1 < 1.4.2-rc2 < 1.4.2 < 1.4.2+3 < 1.4.10
```

The sizes in the demo are made up for the example. The run is deterministic:
pure function calls, no clock and no randomness.

## Tests

```
python -m pytest -q
```

The suite covers parsing (including the invalid shapes), numeric rather than
lexicographic ordering, prerelease and build ordering, hashing and equality, and
every reason code in the decision, including the order the checks run in and the
cases where an unknown size skips a check.

## Notes and limits

- This decides, it does not verify. There is no signature check, no hash check
  and no manifest parsing here; a real client still has to authenticate the
  image before it writes it.
- No rollback protection. If the device needs a monotonic security counter to
  refuse a genuine older-but-signed image, that counter lives outside this
  package.
- Version strings are treated as the only source of truth. If your release
  process can publish two different images with the same version, no comparison
  can save you.
- The free-space check uses whatever the caller reports; it does not query flash.
- Nothing here has been run on hardware, and no claims are made about how a real
  OTA flow behaves on a device.

## Layout

```
ota_policy/          package
tests/               pytest suite
examples/demo.py     the run above
```
