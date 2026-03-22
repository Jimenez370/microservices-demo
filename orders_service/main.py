from fastapi import FastAPI, Depends, HTTPException, status
from sqlalchemy.orm import Session
import httpx
import asyncio
import models, database, rabbitmq
from pydantic import BaseModel
from datetime import datetime

app = FastAPI(title="Orders Service")

models.Base.metadata.create_all(bind=database.engine)

def get_db():
    db = database.SessionLocal()
    try:
        yield db
    finally:
        db.close()

class OrderCreate(BaseModel):
    customer_id: int
    total: float

class OrderOut(BaseModel):
    id: int
    customer_id: int
    total: float
    status: str
    created_at: datetime

    class Config:
        from_attributes = True  # Cambiado para Pydantic V2

@app.post("/orders", response_model=OrderOut, status_code=status.HTTP_201_CREATED)
async def create_order(order: OrderCreate, db: Session = Depends(get_db)):
    async with httpx.AsyncClient() as client:
        try:
            resp = await client.get(f"http://customer_service:8001/customers/{order.customer_id}")
            resp.raise_for_status()
        except httpx.HTTPStatusError as e:
            if e.response.status_code == 404:
                raise HTTPException(status_code=400, detail="Customer does not exist")
            raise HTTPException(status_code=503, detail="Customer service unavailable")
        except Exception:
            raise HTTPException(status_code=503, detail="Customer service unavailable")

    db_order = models.Order(**order.dict())
    db.add(db_order)
    db.commit()
    db.refresh(db_order)
    return db_order

@app.get("/orders/{order_id}", response_model=OrderOut)
def get_order(order_id: int, db: Session = Depends(get_db)):
    order = db.query(models.Order).filter(models.Order.id == order_id).first()
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    return order

@app.on_event("startup")
async def startup_event():
    asyncio.create_task(rabbitmq.consume_customer_events())
