#!/usr/bin/env bash
# Regenerate sbom.json — a CycloneDX 1.6 Software Bill of Materials for the
# app's runtime dependencies (requirements.txt), including every transitive
# dependency with its resolved, installed version.
#
# Deliberately builds SBOM_VENV from a clean virtualenv containing ONLY
# requirements.txt, not the repo's regular dev environment — cyclonedx-bom
# itself (and anything else in requirements-dev.txt) must not leak into the
# SBOM as if it were part of the shipped application.
#
# PIP_VERSION is pinned explicitly (rather than using whatever pip a fresh
# `python3 -m venv` happens to bootstrap) because cyclonedx-py scans the
# whole venv, so pip itself becomes an SBOM component — an unpinned pip
# resolves to whatever version is ambient on the machine that runs this
# script, which drifted the CI check even with requirements.txt otherwise
# unchanged (24.2 locally vs 25.0.1 on a GitHub Actions runner vs 26.1.2
# on another machine, all on the same day).
#
# requirements-lock.txt pins EVERY runtime dependency, including the
# transitive ones (packages that jsonschema/python-docx pull in). Without it,
# a new release of e.g. lxml changes the SBOM overnight and the CI drift check
# fails even though nothing in this repo changed. The lock is passed to pip
# as a *constraints* file (-c): it fixes versions without adding packages, and
# pip stops with an error if it ever disagrees with requirements.txt, so the
# two cannot silently drift apart. It is used ONLY here, so normal installs of
# the app (pip install -r requirements.txt) stay flexible.
#
# Usage:
#   scripts/generate_sbom.sh                 regenerate sbom.json from the lock
#   scripts/generate_sbom.sh --update-lock   re-resolve the newest versions,
#                                            rewrite requirements-lock.txt, then
#                                            regenerate sbom.json. Run this when
#                                            you change requirements.txt or want
#                                            newer transitive dependencies, then
#                                            commit both files.
set -euo pipefail
cd "$(dirname "$0")/.."

PIP_VERSION=26.1.2
LOCK_FILE=requirements-lock.txt
UPDATE_LOCK=0
if [ "${1:-}" = "--update-lock" ]; then
    UPDATE_LOCK=1
fi

SBOM_VENV="$(mktemp -d)/venv"
python3 -m venv "$SBOM_VENV"
"$SBOM_VENV/bin/pip" install --quiet "pip==$PIP_VERSION"
if [ "$UPDATE_LOCK" = 1 ]; then
    # No constraints: let pip pick the newest versions, then record them.
    "$SBOM_VENV/bin/pip" install --quiet -r requirements.txt
    {
        echo "# Exact versions of every runtime dependency (direct + transitive), used ONLY"
        echo "# by scripts/generate_sbom.sh so sbom.json is reproducible. Do not edit by"
        echo "# hand: run 'scripts/generate_sbom.sh --update-lock' (see that script)."
        "$SBOM_VENV/bin/pip" freeze --exclude pip
    } > "$LOCK_FILE"
    echo "$LOCK_FILE rewritten."
else
    "$SBOM_VENV/bin/pip" install --quiet -c "$LOCK_FILE" -r requirements.txt
fi

python3 -m pip show cyclonedx-bom >/dev/null 2>&1 || {
    echo "cyclonedx-bom not installed — run: pip install -r requirements-dev.txt" >&2
    exit 1
}

cyclonedx-py environment "$SBOM_VENV/bin/python" \
    --mc-type application \
    --spec-version 1.6 \
    --output-reproducible \
    --output-file sbom.json

rm -rf "$(dirname "$SBOM_VENV")"
echo "sbom.json regenerated."
