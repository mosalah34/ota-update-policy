"""The update decision.

``decide`` answers one question: given the firmware the device runs, the version
being offered, the size of the offered image and the policy, should the device
update? The answer carries a reason string so a device log or a support call can
say why.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

from .version import Version

# Reason codes. Kept as constants so callers can compare without string typos.
UP_TO_DATE = "up_to_date"
NEWER_VERSION = "newer_version"
DOWNGRADE_BLOCKED = "downgrade_blocked"
DOWNGRADE_ALLOWED = "downgrade_allowed"
PRERELEASE_BLOCKED = "prerelease_blocked"
IMAGE_TOO_LARGE = "image_too_large"
INSUFFICIENT_SPACE = "insufficient_space"


@dataclass(frozen=True)
class UpdatePolicy:
    """What the device is willing to install.

    ``max_image_bytes`` is the largest image the device will accept at all;
    ``free_bytes`` is passed to :func:`decide` per offer, since it changes as the
    device runs. Both are optional, and a check is skipped when either side of it
    is unknown.
    """

    allow_downgrade: bool = False
    allow_prerelease: bool = False
    max_image_bytes: Optional[int] = None

    def __post_init__(self) -> None:
        if self.max_image_bytes is not None and self.max_image_bytes < 0:
            raise ValueError("max_image_bytes must not be negative")


@dataclass(frozen=True)
class Decision:
    """The outcome of an offer."""

    update: bool
    reason: str
    current: Version
    candidate: Version

    def __bool__(self) -> bool:
        return self.update

    def __str__(self) -> str:
        return "%s (%s -> %s): %s" % (
            "update" if self.update else "keep",
            self.current,
            self.candidate,
            self.reason,
        )


def decide(
    current: Version,
    candidate: Version,
    policy: Optional[UpdatePolicy] = None,
    image_bytes: Optional[int] = None,
    free_bytes: Optional[int] = None,
) -> Decision:
    """Decide whether to install ``candidate`` over ``current``.

    The checks run in this order, and the first one that settles the question
    wins: same version, downgrade, prerelease, image larger than the policy
    allows, image larger than the free space.
    """
    policy = policy or UpdatePolicy()
    if not isinstance(current, Version) or not isinstance(candidate, Version):
        raise TypeError("current and candidate must be Version instances")
    for label, value in (("image_bytes", image_bytes), ("free_bytes", free_bytes)):
        if value is not None and value < 0:
            raise ValueError("%s must not be negative" % label)

    def answer(update: bool, reason: str) -> Decision:
        return Decision(update=update, reason=reason, current=current, candidate=candidate)

    if candidate == current:
        return answer(False, UP_TO_DATE)

    if candidate < current:
        return answer(policy.allow_downgrade, DOWNGRADE_ALLOWED if policy.allow_downgrade else DOWNGRADE_BLOCKED)

    if candidate.is_prerelease and not policy.allow_prerelease:
        return answer(False, PRERELEASE_BLOCKED)

    if (
        image_bytes is not None
        and policy.max_image_bytes is not None
        and image_bytes > policy.max_image_bytes
    ):
        return answer(False, IMAGE_TOO_LARGE)

    if image_bytes is not None and free_bytes is not None and image_bytes > free_bytes:
        return answer(False, INSUFFICIENT_SPACE)

    return answer(True, NEWER_VERSION)
