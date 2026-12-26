---
myst:
  html_meta:
    "description": "Connect Plone to the STEP student database, which gets a row for each accepted application"
    "property=og:description": "Connect Plone to the STEP student database, which gets a row for each accepted application"
    "property=og:title": "Set up the database write on acceptance"
    "keywords": "Plone, c-step-intake, PostgreSQL, step_student"
---

# Set up the database write on acceptance

When an application is **accepted**, the add-on inserts the student's row into the program's table:
`step_student` for STEP, and `cstep_student` for CSTEP once that table exists.
It never updates a row that is already there: the insert is
`INSERT ... ON CONFLICT (student_id) DO NOTHING`, so reopening and accepting again leaves the row as it was.
Which form field goes in which column is in the add-on's [`docs/field_mapping.md`](https://github.com/Lenfried/cstepintake/blob/main/backend/packages/c-step-intake-core/docs/field_mapping.md).

The insert is part of the same save as the accept. If the database cannot be reached, refuses the row,
or fails to commit it, the accept is undone: the application stays in **Manual review**,
the staff member sees an error and can try again, and nothing is posted to the [n8n webhook](n8n-webhook.md).
So once the connection string is set, an accepted application always has a row.

The reverse is not fully guaranteed. PostgreSQL saves the row just before Plone finishes saving the accept.
If Plone fails at that moment, for example because the server stops, the row is kept but the application stays in **Manual review**,
and accepting it again leaves that row as it was, even if the application was changed.
This takes a crash at exactly that point, but if it happens, the row has to be checked and fixed by hand.

Failures are logged with the application's path, the table and the PostgreSQL error code and column,
never the error text, which can quote applicant data.

## What has to be in place

| Piece | Where | Value |
|---|---|---|
| Connection string | Environment variable `C_STEP_INTAKE_DB_DSN` on the backend | A libpq connection string that requires a verified TLS connection, for example `postgresql://intake_writer:PASSWORD@db.example.edu/step?sslmode=verify-full&sslrootcert=/etc/ssl/certs/student-db-ca.pem`. Empty turns the write off. |
| Database user | The student database | A user with `INSERT` on `step_student` and `SELECT` on its `student_id` column, plus what it needs to connect, and nothing else. `ON CONFLICT (student_id)` reads that column, so without `SELECT` every insert fails. |
| Table | The student database | `student_id` is the primary key or has a unique constraint. `zip_code` is `text`. `exit_date` allows nulls or has a default, because Plone never writes it. Plone writes `program_status` as `Active`. |

If the connection string is not set, accepts still go through, without a row, and a warning is logged on every accept.
Production must set it.

When the database is on another machine, keep `sslmode=verify-full` and `sslrootcert` in the connection string.
The row holds applicants' names, birth dates, addresses and household income.
Without `sslmode`, the backend never checks the database server's certificate, and it sends the row unencrypted if the server does not offer encryption.
The add-on does not check the setting itself, so ask IT whether the database server accepts encrypted connections and which certificate authority signed its certificate.
`sslrootcert` is the path to that certificate authority's certificate on the backend.
Also ask which hostname or IP address the certificate names: `verify-full` refuses the connection unless it matches the host in the connection string.
For the CUNY server, this has not been checked yet, so the production `sslmode` is not decided.

## Where the connection string is set

It contains a password, so it is never committed.

- **Docker Compose:** [`docker-compose.yml`](https://github.com/Lenfried/cstepintake/blob/main/docker-compose.yml) and
  [`devops/stacks/c-step-intake.example.com.yml`](https://github.com/Lenfried/cstepintake/blob/main/devops/stacks/c-step-intake.example.com.yml)
  pass the variable to the backend container. Locally, put it in the git-ignored `.env` file next to `docker-compose.yml`.
  Start from [`.env.example`](https://github.com/Lenfried/cstepintake/blob/main/.env.example), which also lists what the production database needs.
  The connection string points at the student database. The stack has no PostgreSQL of its own: it stores the Plone site in a Docker volume.
- **In `.env`:** put the value in single quotes:

  ```shell
  C_STEP_INTAKE_DB_DSN='postgresql://intake_writer:PASSWORD@db.example.edu/step?sslmode=verify-full&sslrootcert=/etc/ssl/certs/student-db-ca.pem'
  ```

  The shell command below runs `.env` as shell code. Unquoted, the `&` ends the assignment, so the variable stays unset and accepts go through without a row.
  Docker Compose removes the quotes.
- **Backend without Docker:** `make backend-start` does not read `.env`. Load it first:

  ```shell
  set -a; source .env; set +a
  make backend-start
  ```

The backend must be able to reach the database over the network. The add-on waits at most 5 seconds to connect
and 5 seconds for the insert, because the staff member's click waits for it.

## Test it against a development database

Use a separate development **database** whose table has the same name and structure as the real one.
`--schema-only` copies the columns, constraints and defaults without any student data.
It needs an account that can read the real table's definition, so IT may have to run it:

```shell
createdb step_dev
pg_dump --schema-only --table=step_student "<real database>" | psql step_dev
```

Point `C_STEP_INTAKE_DB_DSN` at `step_dev`. Plone then writes to the same table name as in production,
so nothing changes between development and production except the connection string.

Use a database rather than a schema in the same database: the add-on currently replaces any `options=`
in the connection string, so a `search_path` set there has no effect.

Then, in a local site:

1. Accept a test application, and check that one row appeared with a dashed `student_id` and today's `accepted_date`.
2. Reopen it and accept it again. The row should not change.
3. Stop the database, or set a wrong password, and accept another application. The accept should fail,
   the application should stay in **Manual review**, and n8n should not be called.

Give test applicants an address such as `@example.edu`, so their rows are easy to find and delete.

## The PostgreSQL driver

The add-on depends on `psycopg2`, the PostgreSQL driver the Plone backend image already builds for RelStorage,
Plone's optional PostgreSQL storage (this project does not use it).
PyPI has prebuilt `psycopg2` wheels for Windows only. On Linux and macOS `make install` compiles it,
which needs a C compiler, the PostgreSQL client library with its `pg_config` program, and the Python headers:

- **Debian and Ubuntu:** `build-essential`, `libpq-dev`, and the `-dev` package for the Python version you use, for example `python3.13-dev`.
- **macOS:** the Xcode Command Line Tools and Homebrew's `libpq`, with `$(brew --prefix libpq)/bin` on your `PATH` so the build finds `pg_config`.
