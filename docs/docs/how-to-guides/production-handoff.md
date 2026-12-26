---
myst:
  html_meta:
    "description": "What IT and the deployer must do before the STEP application intake runs in production"
    "property=og:description": "What IT and the deployer must do before the STEP application intake runs in production"
    "property=og:title": "Hand off the intake add-on for production"
    "keywords": "Plone, c-step-intake, production, handoff, PostgreSQL, n8n"
---

# Hand off the intake add-on for production

The add-on is ready for STEP applications. When a program director accepts an application, the add-on inserts the student's row
into the `step_student` table of the STEP student database, a PostgreSQL database on a CUNY server.
It has been tested end to end on a local machine, against a local PostgreSQL table with the same columns.
It has never written a row to the CUNY database.

**Nobody working on this project has a password for the CUNY student database.**
The live n8n instance has a saved connection to that database (an n8n credential), and its password is the only one known.
Plone should not reuse n8n's account: it should have its own, with only the rights it needs.
IT has to create that account first. Until then, nothing below can be tested against the real database.

## 1. Database (IT)

1.  Create a database account for Plone, for example `intake_writer`. Besides what it needs to connect
    (`CONNECT` on the database and `USAGE` on the table's schema), give it only these rights:

    ```sql
    GRANT INSERT ON step_student TO intake_writer;
    GRANT SELECT (student_id) ON step_student TO intake_writer;
    ```

    `SELECT` on `student_id` is needed because the insert skips a student who already has a row, and checking that reads the column.
    For the first test in section 4, grant the same two rights on `students`, a table of fake data on the same server that is used for testing.
    Send the password to whoever runs the Plone server through a password manager, not by email or chat.
2.  Answer three questions about encryption (TLS). Each row holds a student's name, birth date, address and household income.
    - Does the database server accept TLS connections?
    - Which certificate authority signed the server's certificate? The Plone server needs that authority's certificate as a file.
    - Which host name or IP address does the certificate name? The connection string has to use the same one.

    Until these are answered, the encryption setting (`sslmode`) in the production connection string is not decided.
    Settle it before real applications are accepted.
3.  Let the Plone server reach the database server on its PostgreSQL port (5432 unless IT says otherwise).
    Today the database can be reached only from the CUNY network or VPN.
4.  Confirm, for both `step_student` and `students`, that `student_id` is the primary key or unique,
    that `zip_code` is `text`, that `exit_date` allows nulls or has a default, because Plone never writes it,
    and that `program_status` accepts the value `Active`, which Plone writes.

## 2. Server and Plone site (whoever deploys)

1.  Choose the server and the domain. [`devops/stacks/c-step-intake.example.com.yml`](https://github.com/Lenfried/cstepintake/blob/main/devops/stacks/c-step-intake.example.com.yml)
    is a Docker Swarm stack file: replace its `example.com` placeholders with the real domain.
    It runs the backend and frontend images that CI publishes to the GitHub container registry (`ghcr.io`).
    No CI job deploys yet, so the stack is deployed by hand with `docker stack deploy`.
    Nobody has deployed the stack or the images with the add-on yet, so expect to fix things the first time.
2.  Set two environment variables for the backend. The stack file reads them from the shell that runs `docker stack deploy`.
    [`.env.example`](https://github.com/Lenfried/cstepintake/blob/main/.env.example) explains both:
    - `C_STEP_INTAKE_DB_DSN`: the connection string, with Plone's account from section 1.
      [Set up the database write on acceptance](database-write.md) explains its format and the `sslmode` setting.
      Leave it empty until that account exists. Empty turns the database write off, but a connection string that cannot connect makes every accept fail.
    - `C_STEP_INTAKE_N8N_WEBHOOK_TOKEN`: a shared secret, for example from `openssl rand -hex 32`. n8n needs the same value.
3.  Create the Plone site and install the add-on. Installing it turns on STEP only; leave CSTEP off.
4.  Decide how students get Plone accounts, and create an ordinary folder where they apply. Give students the `Contributor` role on that folder only, never site-wide.
    The add-on sets up neither.
5.  Give staff accounts a role. Only `ProgramDirector` (and site administrators) can accept or reject.
    `ProgramStaff` can review applications and ask for more information.
    Also create a Plone account with the `ProgramStaff` role for n8n alone (section 3 explains what it is for).
6.  Set up mail as [Set up the new-application email](new-application-email.md) describes:
    the SMTP server and the site's "From" address in **Site Setup → Mail**, and the staff address that new applications are sent to.

## 3. n8n (whoever runs n8n)

[Set up the staff-decision webhook to n8n](n8n-webhook.md) has the details. In short:

1.  Import [`n8n/application-decision-workflow.json`](https://github.com/Lenfried/cstepintake/blob/main/n8n/application-decision-workflow.json).
2.  Create three credentials: the Header Auth token (header `X-STEP-Token`, the same value as `C_STEP_INTAKE_N8N_WEBHOOK_TOKEN`),
    the Plone account for n8n from section 2, and the SMTP account.
    n8n uses the Plone account to fetch each decided application from Plone's REST API, for the student's details in the emails.
3.  Set the Plone address and the sender addresses in the workflow's nodes. The webhook guide names the nodes.
4.  Activate the workflow, and copy its production webhook URL into the Plone registry record `c_step_intake.n8n_webhook_url`.
    Registry records are edited on the backend, at the site's `portal_registry` page
    (for example `http://localhost:8080/Plone/portal_registry`; filter on `c_step_intake`).
5.  Check the network in both directions: Plone must reach the n8n webhook, and n8n must reach Plone's REST API.
    Today n8n can be reached only over VPN.
6.  Check that no workflow in the live n8n instance also inserts into `step_student`.
    The workflow in this repository does not, but the live instance has not been checked.
    If one does, it and Plone would write rows for the same students, and whichever writes second would be skipped or fail.

## 4. Test in this order

Every submitted application waits in **Manual review** until a staff member accepts it, rejects it or asks for more information.
Run the tests on a server that can reach the CUNY database (section 1, step 3).
[Set up the database write on acceptance](database-write.md) also describes a local test database; these tests use the CUNY server instead.

1.  **Against the fake-data table.** Run the branch `test-against-students-table`
    ([pull request #3](https://github.com/Lenfried/cstepintake/pull/3), which must never be merged)
    from source: check out the branch, run `make install`, and start the backend and frontend as the README describes.
    `make backend-start` does not read `.env`, so load the connection string first, as [Set up the database write on acceptance](database-write.md) shows.
    It writes to `students` instead of `step_student`. Give the test students `@example.edu` addresses, so their rows are easy to find.
    With Plone's new account in the connection string:
    1. Accept a test application, and check that one row appears.
    2. Reopen it (directors can reopen a decided application) and accept it again. The row should not change.
    3. Put a wrong password in the connection string, restart the backend, and accept another application.
       The accept should fail and the application should stay in **Manual review**. If n8n is connected, it should send no email.
    4. Ask IT to delete the test rows from `students` and to revoke Plone's rights on it.
2.  **End to end, against `step_student`.** Deploy `main`. As a student, submit a test application
    with an email address you can read, so you can see n8n's email.
    Staff should get the new-application email. A director accepts it, a row appears in `step_student`, and n8n emails the student.
    Try a rejection and a request for more information too. Then ask IT to delete the test row, since Plone's account cannot delete rows.

## 5. Open program questions

These do not block going live. The add-on never accepts or rejects an application by itself,
and the eligibility panel that staff see only advises.
The add-on's [`field_mapping.md`](https://github.com/Lenfried/cstepintake/blob/main/backend/packages/c-step-intake-core/docs/field_mapping.md), section 9, has the full questions.

- **STEP rules:** Does free or reduced-price lunch, public assistance or foster care count regardless of income (Q2)?
  Is the GPA on a 0–100 or a 4.0 scale (Q4)? Someone should also check the 2026–2027 income table in the add-on's
  `eligibility/step_criteria.py` against the table NYSED publishes.
- **Data:** Should race and ethnicity be separate questions (Q5)? Is `current_grade` always a whole number from 7 to 12 (Q9)?
- **CSTEP only, which is off:** Does underrepresented-minority status qualify on its own (Q1)?
  Is the clarification statement the applicant's answer or a staff judgment (Q3)? Which majors count (Q7)?

## 6. Known limit if Plone crashes during an accept

PostgreSQL saves the row just before Plone saves the accept. If the Plone server stops between the two, the row exists but the application stays in **Manual review**.
Accepting it again leaves the row as it was, so if the application was changed in between, the row still has the old values.
This takes a crash at exactly that moment. If it happens, IT has to check and fix the row, since Plone's account cannot change rows.

## 7. After the tests pass

Close pull request #3 without merging it, and delete its branch.
