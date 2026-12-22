---
myst:
  html_meta:
    "description": "Docker image and CI status after the intake add-on moved into this repository"
    "property=og:description": "Docker image and CI status after the intake add-on moved into this repository"
    "property=og:title": "Docker images and CI status"
    "keywords": "Plone, c-step-intake, Docker, CI, mxdev"
---

# Docker images and CI status

Until the intake add-on moved into this repository, CI and both Docker images failed from a fresh clone:
the add-on had to be cloned by hand into `backend/sources/`, which git ignores, and nothing else fetched it.
CI had failed on that since 2026-10-19.

## What changed

- **Backend:** the add-on is in `backend/packages/c-step-intake-core`, installed from that path.
  `mx.ini` lists no packages any more. The backend image's build context, `backend/`, now contains the add-on.
- **Frontend:** the Volto add-on is in `frontend/packages/volto-c-step-intake-core`, inside the frontend image's build context,
  and `frontend/Dockerfile` copies it next to `volto-c-step-intake`.
- **Tests:** `make test` in `backend` runs this project's tests and then the add-on's.

## Not yet verified

Neither image has been built since the move, and CI has not run on it. The backend tests and Ruff pass locally,
and pnpm resolves the frontend workspace with the add-on at its new path.

## Known problems

1. **mxdev rewrites `backend/pyproject.toml`.** `make install` and the backend Dockerfile run the latest mxdev
   (5.4.1 on 2026-12-21), which removes most of `constraint-dependencies` from `pyproject.toml`:
   491 pinned versions become 43. This happens on `main` too, before the add-on moved.
   Locally it leaves `pyproject.toml` changed after every `make install`. In the image build, `uv sync` then
   resolves without the pins. mxdev has nothing left to fetch, so one fix is to drop the mxdev step
   from the `install` target and the Dockerfile. Another is to pin an mxdev version that leaves the file alone.
2. **`psycopg2` on Linux.** The add-on depends on `psycopg2`, which compiles against libpq on Linux.
   CI runners and Linux machines need `libpq-dev` and `python3-dev`.
   The backend image builds on `plone/server-builder`, which already compiles `psycopg2` for RelStorage.
