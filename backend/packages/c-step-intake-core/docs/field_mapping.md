# Plone → PostgreSQL field mapping

**Status:** reconciled against the live `step_student` table (STEP), draft (CSTEP)
**Owners:** STEP/CSTEP dev team (mapping and the insert) · IT (database and table schema)
**Source of truth:** [`src/c_step_intake/db/field_map.py`](../src/c_step_intake/db/field_map.py)

This document is the human-readable view of `field_map.py`. If the two ever
disagree, the code wins — but they shouldn't, because
`tests/test_schema_coverage.py` fails if a form field is added without a
mapping decision, and `tests/test_field_map.py` fails on duplicate or
program-mismatched columns.

---

## 1. Scope and ownership

We produce the row and insert it when an application is accepted
(`db/writer.py`); IT owns the database and the table schema. The insert is part
of the accept's transaction, so if it fails the accept is rolled back. See
"Database write on acceptance" in the README for configuration.

```
applicant → Plone form → submit → eligibility rules → workflow state
                                                          │ staff accept
                                                          ▼
                                        db.serializer.to_row(obj)
                                              │
                                              └→ { column: value, ... }
                                                 db.writer: INSERT into
                                                 field_map.table_for(program)
```

`to_row()` returns a plain dict keyed by the column names below. The same
values, keyed by Plone field name instead, are what the eligibility rules
evaluate — one mapping, two consumers, so the decision and the stored record
can never disagree.

Because each program has its own table (§2), a row is only meaningful
alongside the table it belongs to. `field_map.table_for(program)` supplies
that; the row itself carries no program column.

**Open for IT:** how the row is handed over. We recommend IT **pulls** (we
expose a read endpoint per application, IT polls or reads on demand) rather
than Plone pushing. A pull is retry-safe, needs no database credentials
inside Plone, and a failed write can't silently lose an application. If push
is preferred, we'd want a durable outbox on our side so a failed write is
retried rather than dropped. This choice does not affect any column below.

---

## 2. Table structure

**One table per program, written directly.**

| Program | Table | Status |
|---|---|---|
| STEP | `step_student` | live, reconciled |
| CSTEP | `cstep_student` | tentative name; table not started |

- **No `program` discriminator column.** The program is implied by which
  table the row lands in. `to_row()` therefore emits no `program` key, and
  `field_map.table_for(program)` is how the destination travels with the row.
- **A row is written only on acceptance.** Undecided and rejected
  applications stay in Plone and never reach the table, so `step_student`
  holds accepted students only. The insert runs on the `accept`
  transition, not on submit.
- **The database owns the row afterwards.** The hand-off must **insert, never
  update** (`INSERT ... ON CONFLICT (student_id) DO NOTHING`), so a retried or
  duplicated hand-off can't overwrite a student's current `program_status`.
  If a director reopens an accepted application in Plone, the database row is
  not touched.
- **Audit detail stays in Plone.** The live table has no columns for the
  decision reason, time or rules version, so those are not written. They live
  in the application's Plone annotations (the full decision history).

CSTEP having its own table is what unblocks STEP shipping before CSTEP
development is authorised. The cost is that cross-program reporting — which
the NYSED interim report needs — becomes a `UNION` across two tables rather
than one query with a `WHERE program = …`.

---

## 3. Shared columns — both programs

| Plone field | Column | Type | PII |
|---|---|---|---|
| *(derived: Plone UID)* | `student_id` | `uuid` | |
| *(derived: date of the first `submit`)* | `application_date` | `date` | |
| *(derived: creation date)* | `created_date` | `date` | |
| *(derived: modification date)* | `last_update` | `date` | |
| `first_name` | `first_name` | `text` | ● |
| `last_name` | `last_name` | `text` | ● |
| `date_of_birth` | `date_of_birth` | `date` | ● |
| `gender` | `gender` | `text` | |
| `ethnicity` | `ethnicity` | `text` | |
| `student_email` | `student_email` | `text` | ● |
| `student_phone_number` | `student_phone_number` | `text` | ● |
| `street_address` | `street_address` | `text` | ● |
| `city` | `city` | `text` | |
| `state` | `state` | `text` | |
| `zip_code` | `zip_code` | `text` | |
| `nys_resident` | `nys_resident` | `boolean` | |
| `household_size` | `household_size` | `integer` | |
| `household_income` | `household_income` | `integer` | ● |
| `other_economic_disadvantage` | `other_economic_disadvantage` | `text` | |

`household_income` is **nullable by design** — an applicant may establish
economic disadvantage categorically instead of disclosing a dollar figure.
The live column is `integer`, so cents are dropped at write; that's fine for
an annual household figure, but it is a decision rather than an accident.
The form refuses an income above 2,147,483,647, the most an `integer` column
holds, so a mistyped figure is caught on the form instead of failing the
accept.

`household_size` is an integer 1–9, where **9 means "9 or more"**.

`other_economic_disadvantage` stores `public_assistance`, `foster_care` or
`ward_of_state`.

`application_date` is the date the student first submitted the application;
a resubmission after a request for more information keeps it. `created_date`
is when the student started the draft, so it can be earlier (see Q8).

### Stored values are codes, not prose

The through-the-web form stored the entire option text as the field value —
`economically_disadvantaged` held a ~300-character paragraph. This version
stores short stable codes (`public_assistance`, `foster_care`,
`computer_science_bs`, `junior`, …) with the prose as the display label. Option
wording can then be reworded for applicants without invalidating stored rows
or breaking report queries. Full code lists are in
[`vocabularies.py`](../src/c_step_intake/vocabularies.py).

---

## 4. STEP-only columns (grades 7–12)

| Plone field | Column | Type | PII |
|---|---|---|---|
| `school_name` + `school_name_other` | `school_name` | `text` | |
| `current_grade` | `current_grade` | `integer` | |
| `cumulative_gpa` | `cumulative_gpa` | `numeric` | |
| `free_reduced_lunch` | `free_reduced_lunch` | `boolean` | |
| `parent1_first_name` | `parent1_first_name` | `text` | ● |
| `parent1_last_name` | `parent1_last_name` | `text` | ● |
| `parent1_email` | `parent1_email` | `text` | ● |
| `parent1_phone` | `parent1_phone` | `text` | ● |
| `parent2_first_name` | `parent2_first_name` | `text` | ● |
| `parent2_last_name` | `parent2_last_name` | `text` | ● |
| `parent2_email` | `parent2_email` | `text` | ● |
| `parent2_phone` | `parent2_phone` | `text` | ● |

Parent 1 is required, parent 2 optional. STEP applicants are minors, so
guardian contact is a legal requirement rather than a nice-to-have — worth
noting for retention and access-control decisions on these columns.

`cumulative_gpa` maps straight across now that STEP has its own table; there
is no longer any need for a shared `application_gpa` column aliasing STEP's
`cumulative_gpa` and CSTEP's `gpa` onto one name.

`school_name` is chosen from a pick-list of NYSED secondary schools
(`data/step_schools.json`), so it is stored in NYSED reporting format:
`NAME  (COUNTY) BEDSCODE`, e.g. `YORK EARLY COLLEGE ACADEMY  (QUEENS)
342800011284`, with two spaces before the county. When the applicant chooses
"My school isn't listed", the column holds `school_name_other` as typed
instead, which is **not** in that format; staff should correct it before
accepting the application. `school_name_other` is therefore listed in
`field_map.UNMAPPED`.

`current_grade` is written as an integer (7–12) to match the live column. See
Q9.

`stem_statement` (STEP eligibility condition 3b, STEM need) is deliberately
**not** written to `step_student`. Program staff read it in Plone during
review, so it is listed in `field_map.UNMAPPED` and needs no column.

---

## 5. CSTEP-only columns (college)

**Provisional.** The CSTEP tables do not exist yet — development on the CSTEP
side is not authorised — so none of these have been reconciled against a live
column. Expect the same treatment STEP got: the CSTEP table will mirror
the STEP one, and these column names may change to match whatever
that table turns out to look like.

| Plone field | Column | Type | PII |
|---|---|---|---|
| `emplid` | `empl_id` | `text` | ● |
| `classification` | `classification` | `text` | |
| `major` + `major_other` | `major_at_application` | `text` | |
| `degree_type` | `degree_type` | `text` | |
| `gpa` | `gpa` | `numeric` | |
| `support_statement` | `statement_support` | `text` | |
| `career_aspiration` | `career_aspiration` | `text` | |
| `consent` | `consent` | `boolean` | |
| `email_consent` | `email_consent` | `boolean` | |

`major_at_application` collapses two Plone fields: it holds `major`, or the
free-text `major_other` when `major = 'other'`. `major_other` is therefore
listed in `field_map.UNMAPPED` — deliberately not its own column.

`empl_id` is stored as text, not an integer: CUNY EMPLIDs are fixed-width
8-digit identifiers and leading zeros must survive.

`career_aspiration` is optional. CSTEP eligibility is not limited to
applicants already majoring in a STEM field or licensed profession — an
applicant whose major is outside that list may still qualify on the strength
of an intended STEM/licensure career, and this column captures that. Which
majors qualify, and whether a stated career goal is sufficient on its own,
are not yet decided — see Q7.

---

## 6. Decision columns

| Source | Column | Type |
|---|---|---|
| date of the `accept` transition | `accepted_date` | `date` |
| `Active` (`field_map.STATUS_ON_ACCEPT`) | `program_status` | `text` |

`program_status` tracks a student's enrolment (`exit_date` sits beside it).
A row is written only on acceptance, so the insert always writes `Active`.
After that only the database side changes it; the insert never overwrites an
existing row.

`accepted_date` is read from workflow history rather than recorded separately:
the transition is the event, and duplicating it into an annotation would give
two sources that can disagree.

Decision reason, decision time and rules version are **not** written to the
database (the live table has no columns for them). Full decision history,
including `rules_version`, stays in Plone annotations, so a past outcome can
still be explained to an auditor from there.

`exit_date` exists on the table but this add-on never writes it: it belongs
to enrolment, after acceptance. It is listed in `field_map.NOT_POPULATED`.

---

## 7. Columns IT needs to add or change

Nothing is required. All 34 columns of `step_student` are mapped except
`exit_date`, which belongs to enrolment and is never written by this add-on.

### Deferred

Not written for now, because every application goes to manual review and staff
work from Plone. Add these to the table if they should reach the database
later:

| Column | Type | Source |
|---|---|---|
| `gpa_scale` | `text` | needs a form question first; see Q4 |
| `decision_reason` | `text` | Plone decision record |
| `decided_at` | `timestamptz` | Plone decision record |
| `rules_version` | `text` | Plone decision record |

### Must stay `text`

`zip_code` is `text` on the live table. Keep it that way: as an `integer`, a
ZIP+4 (`11451-0001`) could not be stored and a leading zero would be lost
(`06390` would become `6390`). The form stores text and we write text.

### Handled in the serializer

| Column | Live type | Written as |
|---|---|---|
| `current_grade` | `integer` | int, 7–12 (no loss) |
| `state` | `text` | two-letter code |

---

## 8. PII and access control

Sixteen of the STEP table's columns are marked ● above;
`field_map.pii_columns()` returns the list programmatically so it can drive
IT's access review rather than being transcribed by hand.

Two notes for the database side:

- `student_id` is the Plone UID, which is opaque. It is safe as a join key
  and in URLs. We deliberately do **not** derive Plone object ids from
  applicant names, so applicant identity never appears in a URL, a web server
  log, or a referrer header.
- STEP rows contain minors' contact details plus their guardians'. If row-level
  security or a restricted reporting view is on the table, these are the rows
  that need it.

Note that only `student_id`, `first_name` and `last_name` are `NOT NULL`, so
the database enforces no completeness at all. Nothing in Plone does either:
`REQUIRED_AT_SUBMIT` in [`rules.py`](../src/c_step_intake/eligibility/rules.py)
only lists the missing answers for staff, and accepting checks permission,
not completeness. An incomplete application can be accepted and written.

---

## 9. Open questions

Q1–Q3 and Q7 change the *rules*; Q4–Q6 and Q8–Q10 change the *columns*.
Q6, Q8 and Q10 are resolved.

**Q1 — Does underrepresented-minority status establish eligibility on its
own?** CSTEP eligibility is normally "historically underrepresented minority
**or** economically disadvantaged." The decision table only tests income, so
as written it would reject a URM applicant whose household income is above
threshold. Needs the program director's answer before any reject rule ships.

**Q2 — Do the categorical indicators override the income test?** If an
applicant reports free/reduced lunch, public assistance, or foster care, does
that establish economic disadvantage regardless of the income figure? Under
NYSED rules we believe yes. As the decision table stands, an applicant on
SNAP who also reports gross income would be rejected by the "income too high"
rule.

**Q3 — Is "Clarification Statement = No" an applicant answer or a staff
judgment?** `support_statement` is required on the form, so it can never be
absent — meaning decision-table rows 3 and 5 can never fire and every such
applicant lands in Manual Review instead. Either the field becomes optional,
or "No" means *staff judged the statement inadequate*, which makes it a
reviewer input rather than an applicant field.

**Q4 — What scale is a high-school GPA on?** NYC high schools commonly report
a 0–100 average; others report 4.0. The form currently accepts 0–100 to avoid
rejecting valid input, which means `cumulative_gpa` alone is ambiguous and
any GPA rule is unsafe. Either add a `gpa_scale` question to the STEP form
(our recommendation; the `gpa_scale` column would then need adding, see §7) or require
one scale and state it on the form.

**Q5 — Should race and ethnicity be separate questions?** Federal and NYSED
reporting treats Hispanic/Latino ethnicity as a separate question from race,
and race as multi-select. The current single combined field cannot produce
those two report fields, and changing it later is a data migration. Cheap to
fix now; expensive after the first cohort.

**Q6 — Resolved.** Rejected and undecided applications live only in Plone,
and they are kept for as long as possible, with no purge. Plone never deletes
an application by itself, so nothing needs to be built, and no
`retention_expires_at` column is needed.

**Q7 — Which majors count as a STEM field or licensed profession, and is
`career_aspiration` sufficient on its own?** CSTEP eligibility is normally
available either through a qualifying major or an applicant's stated intent
to pursue one. The `MAJOR` vocabulary has no STEM/non-STEM classification
today, and `career_aspiration` has no corresponding rule in
`eligibility/rules.py`. Needs the program director's list of qualifying
majors/professions before any major-based rule ships.

**Q8 — Resolved.** `application_date` is the date the student submits the
form: the first `submit` transition, so resubmitting after a request for more
information keeps the original date. `created_date` stays the date the draft
was created. Both are `date`, so same-day applications cannot be ordered; if a
waitlist ever needs that, one of them should be `timestamptz`.

**Q9 — Is `current_grade` always an integer 7–12?** The live column is
`integer`, so we write an int. A non-numeric value later (`'ungraded'`, a
transfer student, a non-US label) would need the column changed to `text`
first.

**Q10 — Resolved.** `program_status` is enrolment status, owned by the
database side. Rows are inserted only on acceptance, so the column never holds
an application state, and a new row starts as `Active`.

---

## 10. Changing this mapping

1. Edit `field_map.py` — it is plain data, no Plone imports.
2. Run `make test` in `backend/`, or `make backend-test` from the repository
   root. `test_schema_coverage.py` will fail if a form field has no mapping
   decision; `test_field_map.py` will fail on duplicates or program
   mismatches.
3. Update this document.
4. Send IT the diff of section 7 if columns changed.
