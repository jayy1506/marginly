from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File as FastAPIFile, Query
from sqlalchemy.orm import Session
from sqlalchemy import or_
from app.core.deps import get_db, require_admin
from app.models.user import User
from app.models.request import Request, RequestStatus, ServiceType
from app.models.file import File as FileModel, FileKind
from app.schemas.request import RequestOut
from app.schemas.file import FileOut
from app.schemas.admin import AdminRequestUpdate
from app.routers.requests import serialize_request
from app.services.storage import storage_service
from app.services.email import email_service

router = APIRouter(prefix="/admin", tags=["admin"])

@router.get("/requests", response_model=List[RequestOut])
def get_all_requests(
    status: Optional[RequestStatus] = Query(None),
    service_type: Optional[ServiceType] = Query(None),
    search: Optional[str] = Query(None),
    db: Session = Depends(get_db),
    admin_user: User = Depends(require_admin),
):
    query = db.query(Request)

    if status:
        query = query.filter(Request.status == status)
    if service_type:
        query = query.filter(Request.service_type == service_type)
    if search:
        search_pattern = f"%{search}%"
        query = query.filter(
            or_(
                Request.title.ilike(search_pattern),
                Request.contact_email.ilike(search_pattern),
                Request.research_area.ilike(search_pattern),
                Request.university.ilike(search_pattern),
            )
        )

    requests = query.order_by(Request.created_at.desc()).all()
    return [serialize_request(r) for r in requests]

@router.patch("/requests/{request_id}", response_model=RequestOut)
def update_request(
    request_id: int,
    update_data: AdminRequestUpdate,
    db: Session = Depends(get_db),
    admin_user: User = Depends(require_admin),
):
    r = db.query(Request).filter(Request.id == request_id).first()
    if not r:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Request not found")

    old_status = r.status
    old_price = r.price

    # 1. Update Price if supplied
    if update_data.price is not None:
        r.price = update_data.price
        # If status was submitted or accepted, setting price automatically moves it to price_set
        if r.status in (RequestStatus.SUBMITTED, RequestStatus.ACCEPTED):
            r.status = RequestStatus.PRICE_SET

    # 2. Update Status if explicitly provided
    if update_data.status is not None:
        r.status = update_data.status

    db.commit()
    db.refresh(r)

    # 3. Trigger Email Notifications on Status or Price changes
    if r.status != old_status or (r.price != old_price and r.price is not None):
        if r.status == RequestStatus.ACCEPTED and old_status != RequestStatus.ACCEPTED:
            email_service.notify_request_accepted(r.contact_email, r.title, r.id)

        elif r.status == RequestStatus.REJECTED and old_status != RequestStatus.REJECTED:
            email_service.notify_request_rejected(
                r.contact_email,
                r.title,
                r.id,
                reason=update_data.rejection_reason or ""
            )

        elif r.status == RequestStatus.PRICE_SET and (old_status != RequestStatus.PRICE_SET or r.price != old_price):
            if r.price:
                email_service.notify_price_set(r.contact_email, r.title, r.id, r.price)

        elif r.status == RequestStatus.DELIVERED and old_status != RequestStatus.DELIVERED:
            email_service.notify_delivered(r.contact_email, r.title, r.id)

    return serialize_request(r)

@router.post("/requests/{request_id}/delivery", response_model=RequestOut)
async def upload_delivery(
    request_id: int,
    file: UploadFile = FastAPIFile(...),
    db: Session = Depends(get_db),
    admin_user: User = Depends(require_admin),
):
    r = db.query(Request).filter(Request.id == request_id).first()
    if not r:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Request not found")

    file_url, original_filename, size_bytes = await storage_service.save_file(file)

    delivery_file = FileModel(
        request_id=r.id,
        file_url=file_url,
        original_filename=original_filename,
        kind=FileKind.DELIVERY,
        size_bytes=size_bytes,
    )
    db.add(delivery_file)

    # Advance request status to delivered
    r.status = RequestStatus.DELIVERED
    db.commit()
    db.refresh(r)

    # Dispatch notification to user
    email_service.notify_delivered(r.contact_email, r.title, r.id)

    return serialize_request(r)
