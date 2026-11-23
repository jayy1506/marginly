from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File as FastAPIFile, Form
from sqlalchemy.orm import Session
from app.core.deps import get_db, get_current_user
from app.models.user import User, UserRole
from app.models.request import Request, ServiceType, RequestStatus
from app.models.file import File as FileModel, FileKind
from app.models.comment import Comment as CommentModel
from app.schemas.request import RequestCreate, RequestOut, RequestListItem
from app.schemas.file import FileOut
from app.schemas.comment import CommentCreate, CommentOut
from app.services.storage import storage_service
from app.services.email import email_service

router = APIRouter(prefix="/requests", tags=["requests"])

def serialize_comment(c: CommentModel) -> CommentOut:
    """Enforces strict anonymity for administrative / reviewer replies."""
    is_staff = c.author.role == UserRole.ADMIN
    author_name = "ScholarDesk Academic Team" if is_staff else c.author.name
    return CommentOut(
        id=c.id,
        request_id=c.request_id,
        author_name=author_name,
        is_staff=is_staff,
        message=c.message,
        created_at=c.created_at,
    )

def serialize_request(r: Request) -> RequestOut:
    files_out = [FileOut.model_validate(f) for f in r.files]
    comments_out = [serialize_comment(c) for c in r.comments]
    
    return RequestOut(
        id=r.id,
        user_id=r.user_id,
        service_type=r.service_type,
        title=r.title,
        co_authors=r.co_authors,
        contact_email=r.contact_email,
        research_area=r.research_area,
        details=r.details,
        university=r.university,
        page_count=r.page_count,
        deadline=r.deadline,
        requirements=r.requirements,
        is_own_work_confirmed=r.is_own_work_confirmed,
        status=r.status,
        price=r.price,
        created_at=r.created_at,
        updated_at=r.updated_at,
        files=files_out,
        comments=comments_out,
    )

@router.post("", response_model=RequestOut, status_code=status.HTTP_201_CREATED)
def create_request(
    request_in: RequestCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    # Article has a fixed initial price of 1000 INR
    price = 1000.0 if request_in.service_type == ServiceType.ARTICLE else None

    db_request = Request(
        user_id=current_user.id,
        service_type=request_in.service_type,
        title=request_in.title,
        co_authors=request_in.co_authors,
        contact_email=request_in.contact_email,
        research_area=request_in.research_area,
        details=request_in.details,
        university=request_in.university,
        page_count=request_in.page_count,
        deadline=request_in.deadline,
        requirements=request_in.requirements,
        is_own_work_confirmed=request_in.is_own_work_confirmed,
        status=RequestStatus.SUBMITTED,
        price=price,
    )
    db.add(db_request)
    db.commit()
    db.refresh(db_request)

    # Trigger notification
    email_service.notify_request_received(
        email=db_request.contact_email,
        request_title=db_request.title,
        request_id=db_request.id,
    )

    return serialize_request(db_request)

@router.get("/me", response_model=List[RequestListItem])
def get_my_requests(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    requests = (
        db.query(Request)
        .filter(Request.user_id == current_user.id)
        .order_by(Request.created_at.desc())
        .all()
    )

    result = []
    for r in requests:
        item = RequestListItem(
            id=r.id,
            service_type=r.service_type,
            title=r.title,
            research_area=r.research_area,
            status=r.status,
            price=r.price,
            deadline=r.deadline,
            created_at=r.created_at,
            file_count=len(r.files),
        )
        result.append(item)
    return result

@router.get("/{request_id}", response_model=RequestOut)
def get_request_by_id(
    request_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    r = db.query(Request).filter(Request.id == request_id).first()
    if not r:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Request not found")
    
    # Check permissions: only owner or admin can view
    if r.user_id != current_user.id and current_user.role != UserRole.ADMIN:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied")

    return serialize_request(r)

@router.post("/{request_id}/files", response_model=FileOut, status_code=status.HTTP_201_CREATED)
async def upload_request_file(
    request_id: int,
    file: UploadFile = FastAPIFile(...),
    kind: FileKind = Form(FileKind.DRAFT),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    r = db.query(Request).filter(Request.id == request_id).first()
    if not r:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Request not found")

    if r.user_id != current_user.id and current_user.role != UserRole.ADMIN:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied")

    # Regular users cannot upload delivery files (only admin can deliver)
    if kind == FileKind.DELIVERY and current_user.role != UserRole.ADMIN:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Only editorial staff can upload deliveries.")

    file_url, original_filename, size_bytes = await storage_service.save_file(file)

    db_file = FileModel(
        request_id=r.id,
        file_url=file_url,
        original_filename=original_filename,
        kind=kind,
        size_bytes=size_bytes,
    )
    db.add(db_file)
    db.commit()
    db.refresh(db_file)

    return FileOut.model_validate(db_file)

@router.post("/{request_id}/comments", response_model=CommentOut, status_code=status.HTTP_201_CREATED)
def add_comment(
    request_id: int,
    comment_in: CommentCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    r = db.query(Request).filter(Request.id == request_id).first()
    if not r:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Request not found")

    if r.user_id != current_user.id and current_user.role != UserRole.ADMIN:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied")

    db_comment = CommentModel(
        request_id=r.id,
        author_id=current_user.id,
        message=comment_in.message.strip(),
    )
    db.add(db_comment)
    db.commit()
    db.refresh(db_comment)

    return serialize_comment(db_comment)

@router.get("/{request_id}/comments", response_model=List[CommentOut])
def get_comments(
    request_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    r = db.query(Request).filter(Request.id == request_id).first()
    if not r:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Request not found")

    if r.user_id != current_user.id and current_user.role != UserRole.ADMIN:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied")

    return [serialize_comment(c) for c in r.comments]
