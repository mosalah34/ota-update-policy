"""Firmware version parsing and ordering.

Accepts ``MAJOR.MINOR.PATCH`` with an optional ``-prerelease`` suffix and an
optional build number written ``+17`` or ``+build17``, for example ``1.4.0``,
``1.4.0-rc2`` or ``1.4.0+build17``.

Ordering follows the usual reading of a version number:

1. major, minor, patch compare numerically;
2. a prerelease sorts before the same version without one, so ``1.4.0-rc2`` is
   older than ``1.4.0``;
3. prerelease labels compare as text, so ``rc2`` sorts after ``rc1``;
4. the build number breaks any remaining tie.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from functools import total_ordering
from typing import Tuple

_VERSION_RE = re.compile(
    r"^(?P<major>\d+)\.(?P<minor>\d+)\.(?P<patch>\d+)"
    r"(?:-(?P<prerelease>[0-9A-Za-z][0-9A-Za-z.-]*))?"
    r"(?:\+(?:build)?(?P<build>\d+))?$"
)


@total_ordering
@dataclass(frozen=True)
class Version:
    major: int
    minor: int
    patch: int
    build: int = 0
    prerelease: str = ""

    def __post_init__(self) -> None:
        for label, value in (
            ("major", self.major),
            ("minor", self.minor),
            ("patch", self.patch),
            ("build", self.build),
        ):
            if not isinstance(value, int) or value < 0:
                raise ValueError("%s must be a non-negative int, got %r" % (label, value))
        if self.prerelease and not re.match(r"^[0-9A-Za-z][0-9A-Za-z.-]*$", self.prerelease):
            raise ValueError("invalid prerelease label %r" % (self.prerelease,))

    @classmethod
    def parse(cls, text: str) -> "Version":
        """Parse a version string, rejecting anything ambiguous."""
        if not isinstance(text, str):
            raise TypeError("version must be a string")
        match = _VERSION_RE.match(text.strip())
        if not match:
            raise ValueError(
                "expected MAJOR.MINOR.PATCH[-prerelease][+build], got %r" % (text,)
            )
        build = match.group("build")
        return cls(
            major=int(match.group("major")),
            minor=int(match.group("minor")),
            patch=int(match.group("patch")),
            build=int(build) if build else 0,
            prerelease=match.group("prerelease") or "",
        )

    # -- ordering ----------------------------------------------------------

    def sort_key(self) -> Tuple[int, int, int, int, str, int]:
        """Total order used by the comparisons."""
        released = 0 if self.prerelease else 1
        return (self.major, self.minor, self.patch, released, self.prerelease, self.build)

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, Version):
            return NotImplemented
        return self.sort_key() == other.sort_key()

    def __lt__(self, other: "Version") -> bool:
        if not isinstance(other, Version):
            return NotImplemented
        return self.sort_key() < other.sort_key()

    def __hash__(self) -> int:
        return hash(self.sort_key())

    def __str__(self) -> str:
        text = "%d.%d.%d" % (self.major, self.minor, self.patch)
        if self.prerelease:
            text += "-" + self.prerelease
        if self.build:
            text += "+%d" % self.build
        return text

    @property
    def is_prerelease(self) -> bool:
        return bool(self.prerelease)
