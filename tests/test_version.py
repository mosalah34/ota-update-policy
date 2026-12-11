import pytest

from ota_policy import Version


def test_parse_plain_version():
    v = Version.parse("1.4.0")
    assert (v.major, v.minor, v.patch, v.build, v.prerelease) == (1, 4, 0, 0, "")
    assert str(v) == "1.4.0"


def test_parse_prerelease_and_build():
    v = Version.parse("2.0.1-rc3+17")
    assert v.prerelease == "rc3"
    assert v.build == 17
    assert v.is_prerelease is True
    assert str(v) == "2.0.1-rc3+17"


def test_parse_ignores_surrounding_whitespace():
    assert Version.parse("  1.0.0  ") == Version(1, 0, 0)


@pytest.mark.parametrize(
    "text",
    ["", "1", "1.2", "1.2.3.4", "v1.2.3", "1.2.x", "1.2.3-", "1.2.3+abc", "-1.2.3"],
)
def test_invalid_versions_are_rejected(text):
    with pytest.raises(ValueError):
        Version.parse(text)


def test_non_string_is_rejected():
    with pytest.raises(TypeError):
        Version.parse(123)


def test_numeric_ordering_is_not_lexicographic():
    assert Version.parse("1.10.0") > Version.parse("1.9.9")
    assert Version.parse("2.0.0") > Version.parse("1.99.99")


def test_prerelease_sorts_before_the_release():
    assert Version.parse("1.4.0-rc2") < Version.parse("1.4.0")
    assert Version.parse("1.4.0-alpha") < Version.parse("1.4.0-beta")
    assert Version.parse("1.4.0-rc1") < Version.parse("1.4.0-rc2")


def test_build_number_breaks_ties():
    assert Version.parse("1.0.0+build2") > Version.parse("1.0.0+build1")
    assert Version.parse("1.0.0") == Version.parse("1.0.0+build0")


def test_equality_and_hashing():
    a = Version.parse("3.2.1")
    b = Version(3, 2, 1)
    assert a == b
    assert hash(a) == hash(b)
    assert len({a, b}) == 1
    assert a != Version.parse("3.2.2")


def test_negative_fields_are_rejected():
    with pytest.raises(ValueError):
        Version(-1, 0, 0)
    with pytest.raises(ValueError):
        Version(1, 0, 0, build=-5)


def test_sorting_a_mixed_list():
    raw = ["1.0.0", "1.0.0-rc1", "0.9.9", "1.0.1", "1.0.0+2"]
    ordered = [str(v) for v in sorted(Version.parse(t) for t in raw)]
    assert ordered == ["0.9.9", "1.0.0-rc1", "1.0.0", "1.0.0+2", "1.0.1"]
