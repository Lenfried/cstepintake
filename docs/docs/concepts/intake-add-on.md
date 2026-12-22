---
myst:
  html_meta:
    "description": "How the STEP/CSTEP intake add-on is wired into c-step-intake"
    "property=og:description": "How the STEP/CSTEP intake add-on is wired into c-step-intake"
    "property=og:title": "The intake add-on"
    "keywords": "Plone, c-step-intake, add-on, Volto"
---

# The intake add-on

The STEP/CSTEP application intake is a Plone add-on (Python package `c_step_intake`, distribution `c-step-intake-core`)
that lives in this repository. It was a separate repository,
[Lenfried/c-step-intake](https://github.com/Lenfried/c-step-intake), until it was merged in with `git subtree`
in the commit titled `Merge the intake add-on into this repository`, keeping its 49 commits.

Those commits recorded the old repository's paths (`src/c_step_intake/...`, `frontend/src/...`),
so `git log` on a path under `backend/packages/c-step-intake-core` stops at the merge.
To read a file's earlier history, ask the second parent of that merge commit for the old path:

```shell
merge=$(git log --format=%h -1 --grep="Merge the intake add-on into this repository")
git log --oneline $merge^2 -- src/c_step_intake/webhooks.py
```

## How it is wired in

- **Backend code:** [`backend/packages/c-step-intake-core`](https://github.com/Lenfried/cstepintake/tree/main/backend/packages/c-step-intake-core).
  [`backend/pyproject.toml`](https://github.com/Lenfried/cstepintake/blob/main/backend/pyproject.toml)
  depends on it and installs it in editable mode from that path (`[tool.uv.sources]`).
  The distribution is named `c-step-intake-core`, not `c-step-intake`, because Python treats
  `c-step-intake` and this project's `c.step.intake` as the same name.
  It is inside `backend/`, so the backend image's build context includes it.
- **Loading:** [`dependencies.zcml`](https://github.com/Lenfried/cstepintake/blob/main/backend/src/c/step/intake/dependencies.zcml)
  includes its ZCML, and
  [`metadata.xml`](https://github.com/Lenfried/cstepintake/blob/main/backend/src/c/step/intake/profiles/default/metadata.xml)
  installs `profile-c_step_intake:default` with this project's profile.
- **Volto:** the Volto add-on `volto-c-step-intake-core` is in
  [`frontend/packages/volto-c-step-intake-core`](https://github.com/Lenfried/cstepintake/tree/main/frontend/packages/volto-c-step-intake-core),
  which the `packages/*` entry of `frontend/pnpm-workspace.yaml` already covers.
  It is a dependency in [`frontend/package.json`](https://github.com/Lenfried/cstepintake/blob/main/frontend/package.json),
  where Volto's add-on registry resolves it, and is listed under `addons` in
  [`volto-c-step-intake`](https://github.com/Lenfried/cstepintake/blob/main/frontend/packages/volto-c-step-intake/package.json).
  The frontend Dockerfile copies it into the image next to `volto-c-step-intake`.
- **Tests:** `make backend-test` runs the add-on's tests after this project's, as a separate pytest session.
- **Lint:** the add-on keeps its original flake8 and isort style for now, so Ruff excludes it
  (`extend-exclude` in `backend/pyproject.toml`).

The add-on's [README](https://github.com/Lenfried/cstepintake/blob/main/backend/packages/c-step-intake-core/README.rst)
and its `docs/` folder have the details of what it does.

## Single-page application forms

STEP and CSTEP add and edit forms show every section on one page, each under its own heading, instead of as tabs.
Two parts of the add-on do this:

- **Classic UI (:8080):** the add-on's `browser/forms.py` turns form tabbing off.
- **Volto (:3000):** Volto ignores that setting. It builds forms from the `@types` schema and draws tabs whenever
  there is more than one fieldset. `volto-c-step-intake-core` merges the fieldsets of these two types into one
  as the schema arrives, adding a heading field for each section. The backend schema is unchanged.

Other content types keep their tabs. The list of types is `config.settings.cStepIntakeSinglePageFormTypes`.

## Eligibility panel

Program staff (Manager, Site Administrator, ProgramDirector, ProgramStaff) see an **Eligibility check** panel
at the top of each submitted application in Volto. It summarises the latest automatic check:
each STEP acceptance condition as met / not met / undetermined, using the 2026-2027 NYSED income limits,
plus an overall conclusion and any missing answers. It never decides an application: every submission goes to staff review.
Applicants, and drafts, show no panel. The data comes from the add-on's `GET <application>/@eligibility` endpoint.
See the add-on's [`docs/eligibility_rules.md`](https://github.com/Lenfried/cstepintake/blob/main/backend/packages/c-step-intake-core/docs/eligibility_rules.md) for the criteria.
