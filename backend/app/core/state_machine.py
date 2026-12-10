from fastapi import HTTPException, status

from app.models.request import RequestStatus

ALLOWED_TRANSITIONS: dict[RequestStatus, set[RequestStatus]] = {
    RequestStatus.SUBMITTED: {
        RequestStatus.APPROVED,
        RequestStatus.QUOTED,
        RequestStatus.REJECTED,
        RequestStatus.CANCELLED,
    },
    RequestStatus.APPROVED: {
        RequestStatus.QUOTED,
        RequestStatus.IN_PROGRESS,
        RequestStatus.REJECTED,
        RequestStatus.CANCELLED,
    },
    RequestStatus.QUOTED: {
        RequestStatus.IN_PROGRESS,
        RequestStatus.REJECTED,
        RequestStatus.CANCELLED,
    },
    RequestStatus.IN_PROGRESS: {
        RequestStatus.READY,
        RequestStatus.REJECTED,
        RequestStatus.CANCELLED,
    },
    RequestStatus.READY: {
        RequestStatus.READY,
        RequestStatus.PAYMENT_SUBMITTED,
        RequestStatus.PAID,
        RequestStatus.CANCELLED,
    },
    RequestStatus.PAYMENT_SUBMITTED: {
        RequestStatus.PAID,
        RequestStatus.READY,  # On payment rejection
    },
    RequestStatus.PAID: {
        RequestStatus.DELIVERED,
        RequestStatus.REVISION_REQUESTED,
        RequestStatus.COMPLETED,
        RequestStatus.REFUND_PENDING,
    },
    RequestStatus.DELIVERED: {
        RequestStatus.REVISION_REQUESTED,
        RequestStatus.COMPLETED,
        RequestStatus.REFUND_PENDING,
    },
    RequestStatus.REVISION_REQUESTED: {
        RequestStatus.IN_PROGRESS,
        RequestStatus.PAID,
        RequestStatus.DELIVERED,
        RequestStatus.COMPLETED,
    },
    RequestStatus.REFUND_PENDING: {
        RequestStatus.REFUNDED,
    },
    RequestStatus.COMPLETED: set(),
    RequestStatus.CANCELLED: set(),
    RequestStatus.REFUNDED: set(),
    RequestStatus.REJECTED: set(),
}


def validate_status_transition(current: RequestStatus, target: RequestStatus) -> None:
    """Enforces valid order status machine transitions; fails closed with HTTP 400."""
    allowed = ALLOWED_TRANSITIONS.get(current, set())
    if target not in allowed:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid order status transition from '{current.value}' to '{target.value}'.",
        )
