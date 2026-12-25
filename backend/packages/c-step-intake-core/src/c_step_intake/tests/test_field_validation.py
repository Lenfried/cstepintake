# -*- coding: utf-8 -*-
"""Bad field values come back as field errors, through REST as in Volto.

plone.restapi reports ValueError and zope.schema.ValidationError as errors on
the field. A plain zope.interface.Invalid raised from a field constraint is
neither, so it escaped as a server error instead of a message on the field.
"""
from c_step_intake.behaviors import applicant_identity
from c_step_intake.behaviors import economic_eligibility
from c_step_intake.content import cstep_application
from c_step_intake.testing import C_STEP_INTAKE_INTEGRATION_TESTING
from c_step_intake.tests.test_eligibility_rules import cstep_payload
from c_step_intake.tests.test_eligibility_rules import step_payload
from decimal import Decimal
from plone.app.testing import setRoles
from plone.app.testing import TEST_USER_ID
from plone.dexterity.utils import createContentInContainer
from plone.restapi.interfaces import IDeserializeFromJson
from zExceptions import BadRequest
from zope.component import getMultiAdapter
from zope.schema import ValidationError
from zope.schema.interfaces import TooBig

import json
import unittest


class TestConstraints(unittest.TestCase):

    def assert_rejected(self, constraint, value, message):
        with self.assertRaises(ValidationError) as raised:
            constraint(value)
        self.assertEqual(message, raised.exception.doc())

    def test_zip_code(self):
        validate = applicant_identity.validate_zip_code
        self.assertTrue(validate('11225'))
        self.assertTrue(validate('11225-1234'))
        self.assert_rejected(
            validate, '1122',
            'Enter a 5-digit ZIP code, optionally as 12345-6789.')

    def test_phone(self):
        validate = applicant_identity.validate_phone
        self.assertTrue(validate('718-262-2000'))
        self.assert_rejected(
            validate, '262-2000',
            'Enter a 10-digit phone number, e.g. 718-262-2000.')

    def test_state_must_be_two_capital_letters(self):
        validate = applicant_identity.validate_state
        self.assertTrue(validate('NY'))
        for value in ('N', '12', 'ny', 'N1', ''):
            self.assert_rejected(
                validate, value,
                'Enter the two-letter state abbreviation in capitals, '
                'e.g. NY.')

    def test_income_must_be_a_finite_amount(self):
        validate = economic_eligibility.validate_income
        self.assertTrue(validate(Decimal('59478.01')))
        for value in ('NaN', 'sNaN', 'Infinity'):
            self.assert_rejected(
                validate, Decimal(value),
                'Enter the income as an amount in US dollars.')

    def test_income_fits_the_database_column(self):
        field = economic_eligibility.IEconomicEligibility['household_income']
        field.validate(Decimal('2147483647'))
        with self.assertRaises(TooBig):
            field.validate(Decimal('2147483648'))
        with self.assertRaises(TooBig):
            field.validate(Decimal('1E+28'))

    def test_emplid(self):
        validate = cstep_application.validate_emplid
        self.assertTrue(validate('12345678'))
        self.assert_rejected(validate, '1234567',
                             'A CUNY EMPLID is 8 digits.')

    def test_consent(self):
        confirm = cstep_application.must_be_true
        self.assertTrue(confirm(True))
        self.assert_rejected(
            confirm, False,
            'You must confirm this to submit your application.')


class TestRestFieldErrors(unittest.TestCase):

    layer = C_STEP_INTAKE_INTEGRATION_TESTING

    def setUp(self):
        self.portal = self.layer['portal']
        self.request = self.layer['request']
        setRoles(self.portal, TEST_USER_ID, ['Manager'])

    def patch(self, obj, **body):
        self.request['BODY'] = json.dumps(body)
        deserializer = getMultiAdapter((obj, self.request),
                                       IDeserializeFromJson)
        with self.assertRaises(BadRequest) as raised:
            deserializer(validate_all=False)
        return {error['field']: error['message']
                for error in raised.exception.args[0]}

    def step(self):
        return createContentInContainer(
            self.portal, 'step_application', checkConstraints=False,
            **step_payload())

    def cstep(self):
        return createContentInContainer(
            self.portal, 'cstep_application', checkConstraints=False,
            **cstep_payload())

    def test_shared_fields(self):
        errors = self.patch(self.step(), zip_code='1122',
                            student_phone_number='262-2000', state='12')
        self.assertEqual(
            {'zip_code', 'student_phone_number', 'state'}, set(errors))
        self.assertEqual(
            'Enter a 5-digit ZIP code, optionally as 12345-6789.',
            errors['zip_code'])

    def test_income(self):
        # Volto sends the number as text.
        errors = self.patch(self.step(), household_income='NaN')
        self.assertEqual(
            {'household_income': 'Enter the income as an amount in US '
                                 'dollars.'},
            errors)
        errors = self.patch(self.step(), household_income='2147483648')
        self.assertEqual({'household_income'}, set(errors))

    def test_cstep_fields(self):
        errors = self.patch(self.cstep(), emplid='1234567', consent=False)
        self.assertEqual({'emplid', 'consent'}, set(errors))
        self.assertEqual('A CUNY EMPLID is 8 digits.', errors['emplid'])
