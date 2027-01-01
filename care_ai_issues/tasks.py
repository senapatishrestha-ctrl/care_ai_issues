import logging

from celery import shared_task

logger = logging.getLogger(__name__)


@shared_task(name="care_ai_issues.check_prescription", ignore_result=True)
def check_prescription(prescription_id: int):
    from care_ai_issues.service import run_check

    try:
        run_check(prescription_id)
    except Exception:
        logger.exception("AI check of prescription %s failed", prescription_id)


@shared_task(name="care_ai_issues.check_service_request", ignore_result=True)
def check_service_request(service_request_id: int):
    from care_ai_issues.service import run_service_request_check

    try:
        run_service_request_check(service_request_id)
    except Exception:
        logger.exception(
            "AI check of service request %s failed", service_request_id
        )
