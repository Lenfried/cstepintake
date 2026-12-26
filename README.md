# c-step-intake

[![Built with Cookieplone](https://img.shields.io/badge/built%20with-Cookieplone-0083be.svg?logo=cookiecutter)](https://github.com/plone/cookieplone-templates/)
[![Black code style](https://img.shields.io/badge/code%20style-black-000000.svg)](https://github.com/psf/black)
[![CI](https://github.com/Lenfried/cstepintake/actions/workflows/main.yml/badge.svg)](https://github.com/Lenfried/cstepintake/actions/workflows/main.yml)

The Plone 6 site where students apply to STEP (the Science and Technology Entry Program) and staff review and decide their applications.
Accepting an application adds the student to the STEP student database, a PostgreSQL database on a CUNY server,
and an n8n workflow emails the student about each decision.
The site is built on the intake add-on in this repository, which also has forms for CSTEP
(the Collegiate Science and Technology Entry Program); those are off by default.

Before going live, read [Hand off the intake add-on for production](./docs/docs/how-to-guides/production-handoff.md).

## Quick Start

### Prerequisites

-   An [operating system](https://6.docs.plone.org/install/create-project-cookieplone.html#prerequisites-for-installation) that runs all the requirements mentioned.
-   [uv](https://6.docs.plone.org/install/create-project-cookieplone.html#uv)
-   [nvm](https://6.docs.plone.org/install/create-project-cookieplone.html#nvm)
-   Python 3.13 or later
-   [Node.js](https://6.docs.plone.org/install/create-project.html#node-js) 24 and pnpm
-   [Make](https://6.docs.plone.org/install/create-project-cookieplone.html#make)
-   [Git](https://6.docs.plone.org/install/create-project-cookieplone.html#git)
-   [Docker](https://docs.docker.com/get-started/get-docker/) (optional)


### Installation

1.  Clone this repository, then change your working directory.

    ```shell
    git clone git@github.com:Lenfried/cstepintake.git c-step-intake
    cd c-step-intake
    ```

2.  Install this code base, including the intake add-on.
    The add-on's `psycopg2` dependency is compiled during the install. On Debian or Ubuntu, install `build-essential`, `libpq-dev`
    and the headers for your Python version (for example `python3.13-dev`) first.
    [The PostgreSQL driver](./docs/docs/how-to-guides/database-write.md#the-postgresql-driver) lists what macOS needs.

    ```shell
    make install
    ```


### Start the servers

1.  Create a new Plone site on your first run.

    ```shell
    make backend-create-site
    ```

2.  Start the backend at http://localhost:8080/.

    ```shell
    make backend-start
    ```

3.  In a new shell session, start the frontend at http://localhost:3000/.

    ```shell
    make frontend-start
    ```

## Intake add-on

The STEP/CSTEP application intake is a Plone add-on (Python package `c_step_intake`) that lives in this repository:

- **Backend:** [`backend/packages/c-step-intake-core`](./backend/packages/c-step-intake-core)
- **Volto:** [`frontend/packages/volto-c-step-intake-core`](./frontend/packages/volto-c-step-intake-core)

It used to be a separate repository, [Lenfried/c-step-intake](https://github.com/Lenfried/c-step-intake),
and was merged in with its history. Its commits used the old repository's paths, so `git log` on the new path stops at the merge;
see [The intake add-on](./docs/docs/concepts/intake-add-on.md), which explains how to read a file's earlier history
and how the add-on is wired in.

> **Note:** [Docker images and CI status](./docs/docs/reference/docker-and-ci-status.md) describes how CI builds
> the backend and frontend images with the add-on in them, and how dependency versions are pinned.

### What the add-on does

- **Content types:** STEP and CSTEP applications, with a review workflow. CSTEP is off by default.
- **Single-page forms:** every form section on one page instead of tabs ([details](./docs/docs/concepts/intake-add-on.md#single-page-application-forms)).
- **Eligibility panel:** staff see each submission checked against the STEP criteria ([details](./docs/docs/concepts/intake-add-on.md#eligibility-panel)).
- **School pick-list:** the STEP school is chosen from 1,998 NYSED secondary schools and stored in
  NYSED reporting format, `NAME  (COUNTY) BEDSCODE`. A "My school isn't listed" choice lets applicants type the name instead;
  staff should correct those before accepting, since they aren't in reporting format.
- **STEP acceptance criteria:** the form collects every condition, including a STEM statement and
  "ward of the State or a county". Each submission is checked against them for staff; nothing is accepted or rejected automatically.
- **Pre-filled fields:** name and email (and CSTEP's EMPLID, where the login provides it) start filled in from the applicant's account.
- **New-application email** to staff: [Set up the new-application email](./docs/docs/how-to-guides/new-application-email.md).
- **Staff-decision webhook:** accept, reject and request-more-information decisions are posted to n8n,
  which emails the student and staff: [Set up the staff-decision webhook to n8n](./docs/docs/how-to-guides/n8n-webhook.md).
- **Database write on acceptance:** accepting an application inserts the student's row into `step_student`.
  If the insert fails, the accept is undone: [Set up the database write on acceptance](./docs/docs/how-to-guides/database-write.md).
  **Open question:** nobody has checked yet whether the CUNY database server accepts encrypted (TLS) connections,
  so the `sslmode` in the production connection string is not decided.
  Without one, the rows (names, birth dates, addresses, household income) go unencrypted if the server does not offer encryption.
  [What has to be in place](./docs/docs/how-to-guides/database-write.md#what-has-to-be-in-place) lists what to ask IT.

To submit and decide a test application, see [Try the application intake in Plone](./docs/docs/how-to-guides/try-it-in-plone.md).
The add-on's [README](./backend/packages/c-step-intake-core/README.rst) and its
[`docs/`](./backend/packages/c-step-intake-core/docs) folder have the details.

### Work on the add-on

Change it here, on a branch of this repository, like any other code: an add-on change and the project changes it needs
(a new dependency in `backend/uv.lock`, an environment variable in the Compose files, docs) go in the same pull request.

Code changes take effect without reinstalling. If the add-on adds GenericSetup files, such as a new
`registry.xml`, existing sites need that import step re-run in `portal_setup`, or the site recreated.
When the add-on ships an upgrade step (the profile version in its `metadata.xml` goes up, as with 1001 for the n8n webhook),
run it from Site Setup → Add-ons instead.

The add-on's code still follows its original flake8 and isort style, so `backend/pyproject.toml` excludes it from Ruff
until it is converted in a change of its own.

### Test the add-on

`make backend-test` runs this project's tests in `backend/tests`, then the add-on's tests.
The two run as separate pytest sessions: this project's `tests/conftest.py` loads pytest-plone,
whose layer fixtures the add-on's tests cannot use. To run only the add-on's tests, from `backend`:

```shell
uv run pytest packages/c-step-intake-core/src/c_step_intake/tests -q
```

Run the Volto add-on's tests from `frontend`:

```shell
pnpm --filter volto-c-step-intake-core exec vitest run
```

### Run the Docker stack locally

> **Note:** this stack has not been tested with the add-on yet, so expect to fix things the first time.

The local Docker Compose stack runs the backend and frontend images behind a Traefik router.
The Plone site is stored in a Docker volume; the stack has no PostgreSQL of its own.
The site is at [http://c-step-intake.localhost](http://c-step-intake.localhost).
To try the database write or the n8n webhook in it, first copy [`.env.example`](./.env.example) to `.env` and fill it in.

```shell
make stack-create-site
make stack-start
```

## Documentation

More documentation is in [`docs/docs/`](./docs/docs/):

- [The intake add-on](./docs/docs/concepts/intake-add-on.md): how it is wired in, forms, eligibility panel
- [Try the application intake in Plone](./docs/docs/how-to-guides/try-it-in-plone.md)
- [Set up the new-application email](./docs/docs/how-to-guides/new-application-email.md)
- [Set up the staff-decision webhook to n8n](./docs/docs/how-to-guides/n8n-webhook.md)
- [Set up the database write on acceptance](./docs/docs/how-to-guides/database-write.md)
- [Hand off the intake add-on for production](./docs/docs/how-to-guides/production-handoff.md)
- [Docker images and CI status](./docs/docs/reference/docker-and-ci-status.md)

## Project structure

- `backend/`: the Plone backend, installed with uv. It holds the project's own policy package `c.step.intake` in `src/`,
  and the intake add-on, Python package `c_step_intake`, in `packages/c-step-intake-core`. They are separate packages.
- `frontend/`: the Volto frontend, with the add-on's Volto package in `packages/volto-c-step-intake-core`.
- `devops/`: the Docker Swarm stack for deployment, with `example.com` placeholders.
- `docs/`: this project's documentation.
- `n8n/`: the n8n workflow that emails students about staff decisions.

CI (`.github/workflows/main.yml`) runs the backend, frontend and docs jobs only for the parts a change touches.

## Code quality assurance

To format the code base and then lint it, run the following shell command.

```shell
make check
```

### Format the codebase

To format the code base, run the following shell command. It rewrites files in place.

```shell
make format
```

| Section | Tool | Description | Configuration |
| --- | --- | --- | --- |
| backend | Ruff | Python code formatting, imports sorting  | [`backend/pyproject.toml`](./backend/pyproject.toml) |
| backend | `zpretty` | XML and ZCML formatting  | -- |
| frontend | ESLint | Fixes most common frontend issues | [`frontend/.eslintrc.js`](./frontend/.eslintrc.js) |
| frontend | prettier | Format JS and Typescript code  | [`frontend/.prettierrc`](./frontend/.prettierrc) |
| frontend | Stylelint | Format Styles (css, less, sass)  | [`frontend/.stylelintrc`](./frontend/.stylelintrc) |

Formatters can also be run within the `backend` or `frontend` folders.

### Lint the codebase

To check the code without changing it, run the following shell command.

```shell
make lint
```

| Section | Tool | Description | Configuration |
| --- | --- | --- | --- |
| backend | Ruff | Checks code formatting, imports sorting  | [`backend/pyproject.toml`](./backend/pyproject.toml) |
| backend | Pyroma | Checks Python package metadata  | -- |
| backend | check-python-versions | Checks Python version information  | -- |
| backend | `zpretty` | Checks XML and ZCML formatting  | -- |
| frontend | ESLint | Checks JS / Typescript lint | [`frontend/.eslintrc.js`](./frontend/.eslintrc.js) |
| frontend | prettier | Check JS / Typescript formatting  | [`frontend/.prettierrc`](./frontend/.prettierrc) |
| frontend | Stylelint | Check Styles (css, less, sass) formatting  | [`frontend/.stylelintrc`](./frontend/.stylelintrc) |

Linters can be run individually within the `backend` or `frontend` folders.


## Internationalization

Generate translation files for Plone and Volto:

```shell
make i18n
```

## Credits and acknowledgements

Generated using [Cookieplone (2.0.0)](https://github.com/plone/cookieplone) and [cookieplone-templates (db76a81)](https://github.com/plone/cookieplone-templates/commit/db76a81d89db7ed23d6873e5323bdbfc63cd6197) on 2026-09-26 18:54:55.210360.
