# -*- coding: utf-8 -*-
"""Email staff when a new application is submitted."""
import logging

from plone import api
import transaction


logger = logging.getLogger('c_step_intake')

REGISTRY_KEY = 'c_step_intake.notification_email'

SUBJECT = 'New {program} application submitted'
BODY = """\
A new {program} application was submitted.

Review it: {url}
Outcome of the automatic check: {outcome}

This message deliberately contains no applicant details.
"""


def notify_new_application(obj, decision):
    """Queue the email to the configured address about a new application.

    The email is sent after the submission commits, never inside it. Plone's
    default mail delivery connects to the SMTP server while the transaction
    votes, so a mail server that is down would otherwise undo the submission.
    Never raises; failures are logged.
    """
    path = obj.absolute_url_path()
    try:
        recipient = api.portal.get_registry_record(
            REGISTRY_KEY, default=None)
        if not recipient:
            return
        message = {
            'recipient': recipient,
            'subject': SUBJECT.format(program=obj.program.upper()),
            'body': BODY.format(
                program=obj.program.upper(),
                url=obj.absolute_url(),
                outcome=decision.outcome,
            ),
        }
        transaction.get().addAfterCommitHook(
            send_after_commit, args=(path, message))
    except Exception:
        logger.exception(
            'Could not queue the new-application notification for %s', path)


def send_after_commit(committed, path, message):
    """After-commit hook: send the email now. Never raises.

    ``immediate=True`` sends straight away instead of joining a transaction,
    which has already finished here.
    """
    if not committed:
        return
    try:
        api.portal.send_email(immediate=True, **message)
    except Exception:
        logger.exception(
            'Could not send the new-application notification for %s', path)
