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
  The backend image's build context, `backend/`, now contains the add-on.
- **No mxdev:** nothing is fetched from source any more, so `make install` and the backend images no longer run mxdev,
  and `mx.ini` is gone. The section "mxdev and the version pins" below explains why.
- **Frontend:** the Volto add-on is in `frontend/packages/volto-c-step-intake-core`, inside the frontend image's build context,
  and `frontend/Dockerfile` copies it next to `volto-c-step-intake`.
- **Tests:** `make test` in `backend` runs this project's tests and then the add-on's.

## CI results

CI ran on the commit that moved the add-on, `f159525`. Every backend job passed, including the backend image build,
and so did the frontend code analysis and i18n checks.
Two jobs failed, for reasons older than the move: the docs build, which CI ran on Python 3.14 although the docs require an older Python,
and the frontend unit tests, which received `--passWithNoTests` twice. Because the unit tests failed, Storybook and the frontend image build were skipped.
A follow-up change fixes both; with it, CI passed every job, including both image builds.

## mxdev and the version pins

`backend/pyproject.toml` pins Plone 6.2.2's tested versions in `constraint-dependencies`.
mxdev 5.4.1 replaced that list with an empty one, because `mx.ini` named no constraints file.
`make install` ran mxdev first and then `repoplone deps constraints`, which wrote the same pins back,
so the file came out unchanged.
The backend image builds ran mxdev and then `uv sync`, with no `repoplone` step,
so `uv sync` resolved again without the pins.
The 301 locked versions stayed the same, because uv keeps the versions in `uv.lock` when they still fit,
but the pins were no longer there to hold any later resolve to Plone's versions.

mxdev had nothing left to fetch, so the mxdev step, its `make mxdev` target and `mx.ini` are removed.
Both Dockerfiles now run `uv sync --locked`, which installs exactly what `uv.lock` lists
and stops the build if `uv.lock` no longer matches `pyproject.toml`.
If that happens, run `uv lock` in `backend` and commit the updated `uv.lock`.
To install a package from git, add its name to `dependencies` in `backend/pyproject.toml`,
point it at the repository under `[tool.uv.sources]`, then run `uv lock` in `backend` and commit `uv.lock`.

## Known problems

1. **`psycopg2` on Linux and macOS.** The add-on depends on `psycopg2`, which has prebuilt wheels for Windows only
   and compiles against libpq everywhere else. Linux machines need a C compiler, `libpq-dev` and the Python headers;
   [Set up the database write on acceptance](../how-to-guides/database-write.md) lists the packages.
   The backend image builds on `plone/server-builder`, which already compiles `psycopg2` for RelStorage.
