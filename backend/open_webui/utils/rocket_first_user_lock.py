"""Lock around "count users == 0 -> admin" plus the insert (GHSA-h3ww-q6xx-w7x3).

Rocket Own_Fix. Without it, simultaneous first logins all see an empty table and
all become administrator. Holding this lock from the count to the insert makes
the decision atomic:

* a process-wide lock (always), which is what serialises SQLite deployments;
* on PostgreSQL also a transaction-scoped advisory lock on a dedicated
  connection, which serialises several workers or replicas.

Do not ``await`` while holding it: the process lock is a plain thread lock.
"""

import logging
import threading
from contextlib import contextmanager

from sqlalchemy import text

from open_webui.internal.db import engine

log = logging.getLogger(__name__)

# Arbitrary constant key of the advisory lock ("rocket first user").
FIRST_USER_LOCK_KEY = 0x524F434B46555352

_PROCESS_LOCK = threading.RLock()


@contextmanager
def first_user_lock():
    with _PROCESS_LOCK:
        if engine.dialect.name == "postgresql":
            with engine.connect() as conn:
                with conn.begin():
                    conn.execute(
                        text("SELECT pg_advisory_xact_lock(:key)"),
                        {"key": FIRST_USER_LOCK_KEY},
                    )
                    yield
        else:
            yield
