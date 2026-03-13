import logging

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from ..database import get_db
from ..schemas import CreateOrderRequest, CreateOrderResponse, OrderResponse
from ..services.orders_service import NotFoundError, create_order, get_order_by_id

router = APIRouter(prefix="/api/orders", tags=["orders"])
logger = logging.getLogger(__name__)


@router.post("", response_model=CreateOrderResponse, status_code=status.HTTP_202_ACCEPTED)
def create_order_endpoint(request: CreateOrderRequest, db: Session = Depends(get_db)):
    try:
        order = create_order(db, request)
        return CreateOrderResponse(order_id=order.id, status=order.status)
    except SQLAlchemyError as exc:
        logger.exception("Database error while creating order")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={"error": "DatabaseError", "message": str(exc)},
        ) from exc


@router.get("/{order_id}", response_model=OrderResponse)
def get_order_endpoint(order_id: str, db: Session = Depends(get_db)):
    try:
        order = get_order_by_id(db, order_id)
        return OrderResponse(
            order_id=order.id,
            status=order.status,
            items=order.items,
            created_at=order.created_at,
            updated_at=order.updated_at,
        )
    except NotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"error": "NotFound", "message": "Order not found"},
        ) from exc
