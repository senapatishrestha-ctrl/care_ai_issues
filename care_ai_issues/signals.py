"""
Checks each new prescription and service request once its transaction commits.
"""

import logging

from django.db import transaction
from django.db.models.signals import post_save

from care.emr.models.medication_request import MedicationRequestPrescription
from care.emr.models.service_request import ServiceRequest
from care_ai_issues.context import CHECKED_STATUSES
from care_ai_issues.settings import plugin_settings

logger = logging.getLogger(__name__)


def queue_check(prescription_id):
    from care_ai_issues.tasks import check_prescription

    try:
        check_prescription.delay(prescription_id)
    except Exception:
        # A failed check must never fail the prescription.
        logger.exception(
            "Could not queue the AI check of prescription %s", prescription_id
        )


def queue_service_request_check(service_request_id):
    from care_ai_issues.tasks import check_service_request

    try:
        check_service_request.delay(service_request_id)
    except Exception:
        # A failed check must never fail the service request.
        logger.exception(
            "Could not queue the AI check of service request %s",
            service_request_id,
        )


def prescription_saved(sender, instance, created, raw=False, **kwargs):
    if raw or not created or not plugin_settings.ENABLED:
        return
    prescription_id = instance.id
    transaction.on_commit(lambda: queue_check(prescription_id), robust=True)


def service_request_saved(sender, instance, created, raw=False, **kwargs):
    if raw or not plugin_settings.ENABLED:
        return
    if instance.do_not_perform or instance.status not in CHECKED_STATUSES:
        return
    if not created and not getattr(instance, "_run_ai_check", False):
        return
    service_request_id = instance.id
    transaction.on_commit(
        lambda: queue_service_request_check(service_request_id), robust=True
    )


def connect_signals():
    post_save.connect(
        prescription_saved,
        sender=MedicationRequestPrescription,
        dispatch_uid="care_ai_issues.prescription_saved",
    )
    post_save.connect(
        service_request_saved,
        sender=ServiceRequest,
        dispatch_uid="care_ai_issues.service_request_saved",
    )
