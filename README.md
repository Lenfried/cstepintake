# c-step-intake

[![Built with Cookieplone](https://img.shields.io/badge/built%20with-Cookieplone-0083be.svg?logo=cookiecutter)](https://github.com/plone/cookieplone-templates/)
[![Black code style](https://img.shields.io/badge/code%20style-black-000000.svg)](https://github.com/psf/black)
[![CI](https://github.com/Lenfried/cstepintake/actions/workflows/main.yml/badge.svg)](https://github.com/Lenfried/cstepintake/actions/workflows/main.yml)

A new project using Plone 6.

## Quick Start

### Prerequisites

-   An [operating system](https://6.docs.plone.org/install/create-project-cookieplone.html#prerequisites-for-installation) that runs all the requirements mentioned.
-   [uv](https://6.docs.plone.org/install/create-project-cookieplone.html#uv)
-   [nvm](https://6.docs.plone.org/install/create-project-cookieplone.html#nvm)
-   [Node.js and pnpm](https://6.docs.plone.org/install/create-project.html#node-js) 24
-   [Make](https://6.docs.plone.org/install/create-project-cookieplone.html#make)
-   [Git](https://6.docs.plone.org/install/create-project-cookieplone.html#git)
-   [Docker](https://docs.docker.com/get-started/get-docker/) (optional)


### Installation

1.  Clone this repository, then change your working directory.

    ```shell
    git clone git@github.com:Lenfried/cstepintake.git c-step-intake
    cd c-step-intake
    ```

2.  Install this code base. The intake add-on is part of this repository, so there is nothing else to fetch.
    On Linux, install `libpq-dev` and `python3-dev` first: the add-on's `psycopg2` dependency compiles against them.

    ```shell
    make install
    ```


### Fire Up the Servers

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

Voila! Your Plone site should be live and kicking!

## Intake add-on

The STEP/CSTEP application intake is a Plone add-on (Python package `c_step_intake`) that lives in this repository:

- **Backend:** [`backend/packages/c-step-intake-core`](./backend/packages/c-step-intake-core)
- **Volto:** [`frontend/packages/volto-c-step-intake-core`](./frontend/packages/volto-c-step-intake-core)

It used to be a separate repository, [Lenfried/c-step-intake](https://github.com/Lenfried/c-step-intake),
and was merged in with its history. Its commits used the old repository's paths, so `git log` on the new path stops at the merge;
see [The intake add-on](./docs/docs/concepts/intake-add-on.md) for how to read a file's earlier history.
[The intake add-on](./docs/docs/concepts/intake-add-on.md) explains how it is wired in.

> **Note:** CI has built the backend image with the add-on in it. [Docker images and CI status](./docs/docs/reference/docker-and-ci-status.md)
> covers the frontend image, and a separate problem `make install` has with the latest mxdev.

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
- **Database write on acceptance:** accepting an application inserts the student's row into the STEP student table.
  If the insert fails, the accept is undone: [Set up the database write on acceptance](./docs/docs/how-to-guides/database-write.md).
  - **`students` is the development table, used for testing.** The add-on writes to it for now.
  - **`step_student` is the production table.** Switch `TABLES` in
    [`field_map.py`](./backend/packages/c-step-intake-core/src/c_step_intake/db/field_map.py) back to it before going live.
  - **Open question:** nobody has checked yet whether the CUNY database server accepts encrypted (TLS) connections,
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

### Local Stack Deployment

> **Note:** this has not been tried since the add-on moved into this repository; see the note under [Intake add-on](#intake-add-on).

Deploy a local Docker Compose environment that includes the following.

- Docker images for Backend and Frontend
- A stack with a Traefik router and a PostgreSQL database
- Accessible at [http://c-step-intake.localhost](http://c-step-intake.localhost)

Run the following commands in a shell session.

```shell
make stack-create-site
make stack-start
```

And... you're all set! Your Plone site is up and running locally!

## Documentation

More documentation is in [`docs/docs/`](./docs/docs/):

- [The intake add-on](./docs/docs/concepts/intake-add-on.md): how it is wired in, forms, eligibility panel
- [Try the application intake in Plone](./docs/docs/how-to-guides/try-it-in-plone.md)
- [Set up the new-application email](./docs/docs/how-to-guides/new-application-email.md)
- [Set up the staff-decision webhook to n8n](./docs/docs/how-to-guides/n8n-webhook.md)
- [Set up the database write on acceptance](./docs/docs/how-to-guides/database-write.md)
- [Docker images and CI status](./docs/docs/reference/docker-and-ci-status.md)

## Project structure

This monorepo consists of the following distinct sections:

- **backend**: Houses the API and Plone installation, utilizing pip instead of buildout, and includes a policy package named c.step.intake.
- **frontend**: Contains the React (Volto) package.
- **devops**: Encompasses Docker stack, Ansible playbooks, and cache settings.
- **docs**: Scaffold for writing documentation for your project.

### Why this structure?

- All necessary codebases to run the site are contained within the repository (excluding existing add-ons for Plone and React).
- Specific GitHub Workflows are triggered based on changes in each codebase (refer to .github/workflows).
- Simplifies the creation of Docker images for each codebase.
- Demonstrates Plone installation/setup without buildout.

## Code quality assurance

To check your code against quality standards, run the following shell command.

```shell
make check
```

### Format the codebase

To format and rewrite the code base, ensuring it adheres to quality standards, run the following shell command.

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

### Linting the codebase
or `lint`:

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

Generate translation files for Plone and Volto with ease:

```shell
make i18n
```

## Credits and acknowledgements

Generated using [Cookieplone (2.0.0)](https://github.com/plone/cookieplone) and [cookieplone-templates (db76a81)](https://github.com/plone/cookieplone-templates/commit/db76a81d89db7ed23d6873e5323bdbfc63cd6197) on 2026-09-26 18:54:55.210360. A special thanks to all contributors and supporters!
