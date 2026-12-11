import pytest

from ota_policy import Decision, UpdatePolicy, Version, decide
from ota_policy.policy import (
    DOWNGRADE_ALLOWED,
    DOWNGRADE_BLOCKED,
    IMAGE_TOO_LARGE,
    INSUFFICIENT_SPACE,
    NEWER_VERSION,
    PRERELEASE_BLOCKED,
    UP_TO_DATE,
)

V = Version.parse


def test_same_version_means_no_update():
    d = decide(V("1.2.3"), V("1.2.3"))
    assert d.update is False
    assert d.reason == UP_TO_DATE
    assert bool(d) is False


def test_newer_release_is_accepted():
    d = decide(V("1.2.3"), V("1.2.4"))
    assert d.update is True
    assert d.reason == NEWER_VERSION
    assert bool(d) is True


def test_downgrade_is_blocked_by_default():
    d = decide(V("1.2.4"), V("1.2.3"))
    assert d.update is False
    assert d.reason == DOWNGRADE_BLOCKED


def test_downgrade_is_allowed_when_the_policy_says_so():
    d = decide(V("1.2.4"), V("1.2.3"), UpdatePolicy(allow_downgrade=True))
    assert d.update is True
    assert d.reason == DOWNGRADE_ALLOWED


def test_prerelease_is_blocked_by_default():
    d = decide(V("1.2.3"), V("1.3.0-rc1"))
    assert d.update is False
    assert d.reason == PRERELEASE_BLOCKED


def test_prerelease_is_accepted_when_allowed():
    d = decide(V("1.2.3"), V("1.3.0-rc1"), UpdatePolicy(allow_prerelease=True))
    assert d.update is True
    assert d.reason == NEWER_VERSION


def test_image_larger_than_the_policy_limit_is_refused():
    policy = UpdatePolicy(max_image_bytes=1_000_000)
    d = decide(V("1.0.0"), V("1.1.0"), policy, image_bytes=1_200_000)
    assert d.update is False
    assert d.reason == IMAGE_TOO_LARGE


def test_image_at_the_limit_is_accepted():
    policy = UpdatePolicy(max_image_bytes=1_000_000)
    d = decide(V("1.0.0"), V("1.1.0"), policy, image_bytes=1_000_000)
    assert d.update is True


def test_image_that_does_not_fit_in_free_space_is_refused():
    d = decide(V("1.0.0"), V("1.1.0"), image_bytes=900_000, free_bytes=800_000)
    assert d.update is False
    assert d.reason == INSUFFICIENT_SPACE


def test_unknown_sizes_skip_the_size_checks():
    d = decide(V("1.0.0"), V("1.1.0"), UpdatePolicy(max_image_bytes=10))
    assert d.update is True
    d = decide(V("1.0.0"), V("1.1.0"), image_bytes=5)
    assert d.update is True


def test_same_version_wins_over_the_size_checks():
    d = decide(
        V("1.0.0"),
        V("1.0.0"),
        UpdatePolicy(max_image_bytes=1),
        image_bytes=500,
        free_bytes=10,
    )
    assert d.reason == UP_TO_DATE


def test_negative_sizes_are_rejected():
    with pytest.raises(ValueError):
        decide(V("1.0.0"), V("1.1.0"), image_bytes=-1)
    with pytest.raises(ValueError):
        decide(V("1.0.0"), V("1.1.0"), free_bytes=-1)
    with pytest.raises(ValueError):
        UpdatePolicy(max_image_bytes=-1)


def test_non_version_arguments_are_rejected():
    with pytest.raises(TypeError):
        decide("1.0.0", V("1.1.0"))


def test_decision_string_is_readable():
    d = decide(V("1.0.0"), V("1.1.0"))
    assert str(d) == "update (1.0.0 -> 1.1.0): newer_version"
    d = decide(V("1.1.0"), V("1.0.0"))
    assert str(d) == "keep (1.1.0 -> 1.0.0): downgrade_blocked"


def test_decision_keeps_both_versions():
    d = decide(V("1.0.0"), V("1.1.0"))
    assert isinstance(d, Decision)
    assert d.current == V("1.0.0")
    assert d.candidate == V("1.1.0")
