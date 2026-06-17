from datetime import datetime, timedelta
from typing import Optional, List
from sqlalchemy.orm import Session

from app import models
from app.config import settings
from app.models import OrderStatus, ApprovalLevel, UserRole, OrderSide


class ApprovalService:
    def create_approval_workflow(self, db: Session, order: models.Order) -> List[models.Approval]:
        approvals = []

        if not order.is_large_order:
            order.status = OrderStatus.APPROVED
            order.requires_approval = False
            db.commit()
            return approvals

        order.status = OrderStatus.PENDING_APPROVAL
        order.requires_approval = True
        order.is_large_order = True
        order.current_approval_level = ApprovalLevel.DEPT_HEAD

        dept_approval = models.Approval(
            order_id=order.id,
            level=ApprovalLevel.DEPT_HEAD,
            deadline=datetime.utcnow() + timedelta(minutes=settings.APPROVAL_TIMEOUT_MINUTES)
        )
        db.add(dept_approval)
        approvals.append(dept_approval)

        risk_approval = models.Approval(
            order_id=order.id,
            level=ApprovalLevel.RISK_COMMITTEE,
            deadline=datetime.utcnow() + timedelta(minutes=settings.APPROVAL_TIMEOUT_MINUTES * 2)
        )
        db.add(risk_approval)
        approvals.append(risk_approval)

        db.commit()
        db.refresh(order)

        return approvals

    def process_approval(
        self,
        db: Session,
        approval_id: int,
        approver: models.User,
        is_approved: bool,
        comment: Optional[str] = None
    ) -> Optional[models.Approval]:
        approval = (
            db.query(models.Approval)
            .filter(models.Approval.id == approval_id)
            .first()
        )
        if not approval:
            return None

        if approval.is_approved or approval.is_rejected:
            return None

        order = approval.order

        if approval.level == ApprovalLevel.DEPT_HEAD:
            if approver.role not in [UserRole.GENERAL_MANAGER, UserRole.RISK_MANAGER]:
                return None
        elif approval.level == ApprovalLevel.RISK_COMMITTEE:
            if approver.role not in [UserRole.RISK_MANAGER, UserRole.GENERAL_MANAGER]:
                return None
        elif approval.level == ApprovalLevel.CRO:
            if approver.role != UserRole.GENERAL_MANAGER:
                return None

        approval.is_approved = is_approved
        approval.is_rejected = not is_approved
        approval.approver_id = approver.id
        approval.comment = comment
        approval.approved_at = datetime.utcnow()

        if not is_approved:
            order.status = OrderStatus.REJECTED
            order.reason = comment
            db.commit()
            return approval

        next_level = self._get_next_level(approval.level)
        if next_level:
            order.current_approval_level = next_level
            order.status = OrderStatus.PENDING_APPROVAL

            existing_next = (
                db.query(models.Approval)
                .filter(
                    models.Approval.order_id == order.id,
                    models.Approval.level == next_level
                )
                .first()
            )
            if not existing_next:
                next_approval = models.Approval(
                    order_id=order.id,
                    level=next_level,
                    deadline=datetime.utcnow() + timedelta(minutes=settings.APPROVAL_TIMEOUT_MINUTES)
                )
                db.add(next_approval)
        else:
            order.status = OrderStatus.APPROVED
            order.current_approval_level = None

        db.commit()
        db.refresh(approval)

        return approval

    def _get_next_level(self, current_level: ApprovalLevel) -> Optional[ApprovalLevel]:
        level_order = [
            ApprovalLevel.DEPT_HEAD,
            ApprovalLevel.RISK_COMMITTEE,
            ApprovalLevel.CRO
        ]
        try:
            idx = level_order.index(current_level)
            if idx < len(level_order) - 1:
                return level_order[idx + 1]
        except ValueError:
            pass
        return None

    def check_timeout_and_escalate(self, db: Session) -> List[models.Order]:
        escalated_orders = []
        now = datetime.utcnow()

        pending_approvals = (
            db.query(models.Approval)
            .join(models.Order)
            .filter(
                models.Approval.is_approved == False,
                models.Approval.is_rejected == False,
                models.Approval.is_escalated == False,
                models.Approval.deadline < now,
                models.Order.status == OrderStatus.PENDING_APPROVAL
            )
            .all()
        )

        for approval in pending_approvals:
            approval.is_escalated = True

            order = approval.order
            next_level = self._get_next_level(approval.level)

            if next_level:
                order.current_approval_level = next_level
                order.status = OrderStatus.ESCALATED

                next_approval = models.Approval(
                    order_id=order.id,
                    level=next_level,
                    deadline=now + timedelta(minutes=settings.APPROVAL_TIMEOUT_MINUTES)
                )
                db.add(next_approval)
            else:
                cro_approval = models.Approval(
                    order_id=order.id,
                    level=ApprovalLevel.CRO,
                    deadline=now + timedelta(minutes=settings.APPROVAL_TIMEOUT_MINUTES)
                )
                db.add(cro_approval)
                order.current_approval_level = ApprovalLevel.CRO
                order.status = OrderStatus.ESCALATED

            escalated_orders.append(order)

        if escalated_orders:
            db.commit()

        return escalated_orders

    def get_pending_approvals(
        self,
        db: Session,
        user: models.User
    ) -> List[models.Order]:
        query = (
            db.query(models.Order)
            .join(models.Approval)
            .filter(
                models.Order.status.in_([OrderStatus.PENDING_APPROVAL, OrderStatus.ESCALATED]),
                models.Approval.is_approved == False,
                models.Approval.is_rejected == False
            )
        )

        if user.role == UserRole.RISK_MANAGER:
            query = query.filter(
                models.Approval.level.in_([
                    ApprovalLevel.DEPT_HEAD,
                    ApprovalLevel.RISK_COMMITTEE,
                    ApprovalLevel.CRO
                ])
            )
        elif user.role == UserRole.GENERAL_MANAGER:
            pass
        else:
            return []

        return query.order_by(models.Order.created_at.desc()).all()

    def get_approvals_by_order(self, db: Session, order_id: int) -> List[models.Approval]:
        return (
            db.query(models.Approval)
            .filter(models.Approval.order_id == order_id)
            .order_by(models.Approval.created_at)
            .all()
        )


approval_service = ApprovalService()
