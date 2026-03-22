from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from pymongo.database import Database

from app.api.deps import get_current_user_id
from app.core.database import get_db
from app.schemas.bill import BillDetail, BillSummary, UploadBillResponse
from app.services.gemini_service import GeminiServiceError
from app.services.ocr import OCRProcessingError
from app.services.parser import ReceiptParsingError
from app.services.bill_service import create_uploaded_bill, get_bill_by_id, list_bills
from app.services.storage import StorageError

router = APIRouter(prefix="/bills", tags=["bills"])


@router.get("", response_model=list[BillSummary])
def read_bills(
    user_id: str = Depends(get_current_user_id),
    db: Database = Depends(get_db),
) -> list[BillSummary]:
    return list_bills(db=db, user_id=user_id)


@router.get("/{bill_id}", response_model=BillDetail)
def read_bill(
    bill_id: str,
    user_id: str = Depends(get_current_user_id),
    db: Database = Depends(get_db),
) -> BillDetail:
    bill = get_bill_by_id(db=db, user_id=user_id, bill_id=bill_id)
    if bill is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Bill not found.")
    return bill


@router.post("/upload", response_model=UploadBillResponse, status_code=status.HTTP_201_CREATED)
async def upload_bill(
    file: UploadFile = File(...),
    user_id: str = Depends(get_current_user_id),
    db: Database = Depends(get_db),
) -> UploadBillResponse:
    try:
        bill = await create_uploaded_bill(db=db, user_id=user_id, upload=file)
    except StorageError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    except GeminiServiceError as exc:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=str(exc)) from exc
    except (OCRProcessingError, ReceiptParsingError) as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc

    return UploadBillResponse(
        message="Bill uploaded and processed.",
        bill=bill,
    )
