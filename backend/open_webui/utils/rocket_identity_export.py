"""Identity export for the Pleiades cutover (Requirement 4.1).

Prints the Identity_Map as JSON, ``{"lowercase-email": "user-id"}``, for every
user. Only the ``id`` and ``email`` columns are selected: no key material, no
password hash, no profile data is read, so nothing sensitive can reach the output.

Run inside the production container, from the application directory::

    python -m open_webui.utils.rocket_identity_export > identity-map.json

Exit codes: 0 map written, 1 two users share a lowercase e-mail (nothing is
written, because the map would be ambiguous), 2 database error.
"""

import contextlib
import json
import sys
from typing import Iterable


class AmbiguousIdentity(Exception):
    """Two different users have the same lowercase e-mail."""


def build_identity_map(rows: Iterable[tuple]) -> dict:
    """Map lowercase e-mail to user id; skips users without e-mail."""
    identity_map: dict = {}
    for user_id, email in rows:
        if not email:
            continue
        key = email.strip().lower()
        if not key:
            continue
        if key in identity_map and identity_map[key] != user_id:
            # Only the e-mail is reported, never an id pair beyond the count.
            raise AmbiguousIdentity(f"more than one user has the e-mail {key}")
        identity_map[key] = user_id
    return identity_map


def load_rows() -> list:
    from open_webui.internal.db import get_db
    from open_webui.models.users import User

    with get_db() as db:
        return [tuple(row) for row in db.query(User.id, User.email).all()]


def main() -> int:
    try:
        # Importing the application prints startup lines; keep stdout pure JSON.
        with contextlib.redirect_stdout(sys.stderr):
            rows = load_rows()
    except Exception as exc:  # database unreachable, table missing, ...
        print(f"error: cannot read users ({type(exc).__name__})", file=sys.stderr)
        return 2
    try:
        identity_map = build_identity_map(rows)
    except AmbiguousIdentity as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    json.dump(identity_map, sys.stdout, indent=2, sort_keys=True, ensure_ascii=False)
    sys.stdout.write("\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
