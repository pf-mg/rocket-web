# Rocket Web database: official PostgreSQL image (Docker Official Image) plus the
# pgvector extension from the official PostgreSQL apt repository (PGDG), which the
# official image already trusts. Major version 19 matches the existing data.
FROM postgres:19-trixie

RUN apt-get update && \
    apt-get upgrade -y --no-install-recommends && \
    apt-get install -y --no-install-recommends postgresql-19-pgvector && \
    rm -rf /var/lib/apt/lists/* && \
    # Rocket: run as the postgres user from the start. The entrypoint only uses
    # gosu to drop root, so it is removed (its old Go runtime carries CVEs).
    rm -f /usr/local/bin/gosu

USER postgres

LABEL rocket.component="rocket-web-postgres"
