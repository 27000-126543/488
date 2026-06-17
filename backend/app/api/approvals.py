from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List

from app.database import get_db
from app.auth import get_current_user
from app import schemas, models
from app.services.approval_service import approval_service

router = APIRouter()


@router.get("/pending", response_model=List[schemas.OrderResponse])
def get_pending_approvals(
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    orders = approval_service.get_pending_approvals(db, current_user)
    return orders


@router.post("/{approval_id}/action", response_model=schemas.ApprovalResponse)
def process_approval(
    approval_id: int,
    action: schemas.ApprovalAction,
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    approval = approval_service.process_approval(
        db, approval_id, current_user, action.is_approved, action.comment
    )
    if not approval:
        raise HTTPException(status_code=404, detail="Approval not found or already processed")
    return approval


@router.get("/order/{order_id}", response_model=List[schemas.ApprovalResponse])
def get_order_approvals(
    order_id: int,
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    return approval_service.get_approvals_by_order(db, order_id)
