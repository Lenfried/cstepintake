# -*- coding: utf-8 -*-
"""The new-application email goes out on first submit only, after commit."""
from unittest import mock

from plone import api
from plone.app.testing import setRoles
from plone.app.testing import TEST_USER_ID
from plone.dexterity.utils import createContentInContainer
from c_step_intake import notifications
from c_step_intake.notifications import REGISTRY_KEY
from c_step_intake.testing import C_STEP_INTAKE_FUNCTIONAL_TESTING
from c_step_intake.testing import C_STEP_INTAKE_INTEGRATION_TESTING
from c_step_intake.tests.test_eligibility_rules import step_payload

import transaction
import unittest

SEND = 'c_step_intake.notifications.api.portal.send_email'


def queued_emails():
    """The (path, message) of each email queued on the current transaction."""
    return [args for hook, args, _kwargs
            in transaction.get().getAfterCommitHooks()
            if hook is notifications.send_after_commit]


class ApplicationMixin(object):

    def make_application(self):
        self.portal = self.layer['portal']
        setRoles(self.portal, TEST_USER_ID, ['Manager'])
        folder = api.content.create(
            container=self.portal, type='Folder', id='applications')
        self.application = createContentInContainer(
            folder, 'step_application', checkConstraints=False,
            **step_payload())


class TestNotifications(ApplicationMixin, unittest.TestCase):

    layer = C_STEP_INTAKE_INTEGRATION_TESTING

    def setUp(self):
        self.make_application()

    def test_default_recipient_is_configured(self):
        self.assertEqual(
            'cstep-n8n@mailings.york.cuny.edu',
            api.portal.get_registry_record(REGISTRY_KEY))

    def test_submit_queues_one_email_without_applicant_details(self):
        with mock.patch(SEND) as send:
            api.content.transition(obj=self.application, transition='submit')
        send.assert_not_called()
        [(path, message)] = queued_emails()
        self.assertEqual(self.application.absolute_url_path(), path)
        self.assertEqual('cstep-n8n@mailings.york.cuny.edu',
                         message['recipient'])
        self.assertIn(self.application.absolute_url(), message['body'])
        self.assertNotIn(self.application.first_name, message['body'])
        self.assertNotIn(self.application.last_name, message['body'])

    def test_resubmit_does_not_send(self):
        api.content.transition(obj=self.application, transition='submit')
        api.content.transition(obj=self.application, transition='request_info')
        api.content.transition(obj=self.application, transition='resubmit')
        self.assertEqual(1, len(queued_emails()))

    def test_empty_address_turns_notifications_off(self):
        api.portal.set_registry_record(REGISTRY_KEY, u'')
        api.content.transition(obj=self.application, transition='submit')
        self.assertEqual([], queued_emails())

    def test_sends_immediately_after_commit(self):
        api.content.transition(obj=self.application, transition='submit')
        [(path, message)] = queued_emails()
        with mock.patch(SEND) as send:
            notifications.send_after_commit(True, path, message)
        send.assert_called_once_with(immediate=True, **message)

    def test_nothing_sent_when_the_submission_rolls_back(self):
        api.content.transition(obj=self.application, transition='submit')
        [(path, message)] = queued_emails()
        with mock.patch(SEND) as send:
            notifications.send_after_commit(False, path, message)
        send.assert_not_called()

    def test_send_failure_is_logged_not_raised(self):
        api.content.transition(obj=self.application, transition='submit')
        [(path, message)] = queued_emails()
        with mock.patch(SEND, side_effect=RuntimeError('smtp down')), \
                self.assertLogs('c_step_intake', 'ERROR') as logs:
            notifications.send_after_commit(True, path, message)
        self.assertIn(path, logs.output[0])


class TestMailServerDown(ApplicationMixin, unittest.TestCase):
    """Real commits: a mail server that refuses connections."""

    layer = C_STEP_INTAKE_FUNCTIONAL_TESTING

    def setUp(self):
        self.make_application()
        api.portal.set_registry_record(
            'plone.email_from_address', 'noreply@example.com')
        transaction.commit()

    def test_submission_commits_when_the_mail_server_is_down(self):
        refused = ConnectionRefusedError(111, 'Connection refused')
        with mock.patch('zope.sendmail.mailer.SMTP',
                        side_effect=refused) as smtp, \
                self.assertLogs('c_step_intake', 'ERROR'):
            api.content.transition(obj=self.application, transition='submit')
            transaction.commit()
        smtp.assert_called_once()
        transaction.abort()
        self.assertEqual('manual_review',
                         api.content.get_state(self.application))
