#!/usr/bin/env python3
"""Computes the Rocket Web image tag.

Format: rocket-web:<rocket-web-version>. The base version (0.6.5) is not part of
the tag; it is in the rocket.base-version image label.
Pure function without I/O, so it can be tested.

Usage: image_tag.py <rocket-web-version>   (prints the tag; exits 2 if invalid)
"""
import re
import sys

REPOSITORY = "rocket-web"
BASE_VERSION = "0.6.5"
# semver without build metadata; pre-release accepts [0-9A-Za-z.-] (valid in a Docker tag).
_VERSION = re.compile(
    r"^(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)"
    r"(?:-[0-9A-Za-z]+(?:[.-][0-9A-Za-z]+)*)?$"
)


def compute_tag(version, base_version=BASE_VERSION):
    """Returns 'rocket-web:<version>'. ValueError if the version or the base is invalid."""
    if not isinstance(version, str) or not _VERSION.match(version):
        raise ValueError(f"invalid Rocket Web version: {version!r}")
    if base_version != BASE_VERSION:
        raise ValueError(f"base-version must be {BASE_VERSION}, got {base_version!r}")
    if len(version) > 128:
        raise ValueError("tag exceeds 128 characters")
    return f"{REPOSITORY}:{version}"


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if len(argv) != 1:
        print("uso: image_tag.py <rocket-web-version>", file=sys.stderr)
        return 2
    try:
        print(compute_tag(argv[0]))
    except ValueError as exc:
        print(f"image-tag: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
