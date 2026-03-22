from celery import Celery

from app.core.config import settings

celery_app = Celery("grocerylens", broker=settings.redis_url, backend=settings.redis_url)
celery_app.conf.task_default_queue = "receipt-processing"


@celery_app.task(name="process_bill")
def process_bill_task(bill_id: str) -> str:
    return f"Queued bill {bill_id}. Replace this task body with OCR and parser orchestration."
