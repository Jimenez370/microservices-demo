import time
from fastapi import FastAPI, Depends, HTTPException, status
from sqlalchemy.orm import Session
import models, database, rabbitmq
from pydantic import BaseModel
from datetime import datetime
import logging

app = FastAPI(title="Customer Service")

# Reintentar conexión a MySQL hasta que esté disponible
max_retries = 10
retry_delay = 3
for attempt in range(max_retries):
    try:
        models.Base.metadata.create_all(bind=database.engine)
        print("✅ Connected to MySQL successfully")
        break
    except Exception as e:
        print(f"⚠️ MySQL connection attempt {attempt+1}/{max_retries} failed: {e}")
        if attempt < max_retries - 1:
            time.sleep(retry_delay)
        else:
            raise

def get_db():
    db = database.SessionLocal()
    try:
        yield db
    finally:
        db.close()

class CustomerCreate(BaseModel):
    name: str
    email: str

class CustomerOut(BaseModel):
    id: int
    name: str
    email: str
    created_at: datetime

    class Config:
        from_attributes = True  # Cambiado de orm_mode a from_attributes para Pydantic V2

@app.post("/customers", response_model=CustomerOut, status_code=status.HTTP_201_CREATED)
async def create_customer(customer: CustomerCreate, db: Session = Depends(get_db)):
    db_customer = models.Customer(**customer.dict())
    db.add(db_customer)
    db.commit()
    db.refresh(db_customer)

    await rabbitmq.publish_customer_created({
        "id": db_customer.id,
        "name": db_customer.name,
        "email": db_customer.email
    })

    return db_customer

@app.get("/customers/{customer_id}", response_model=CustomerOut)
def get_customer(customer_id: int, db: Session = Depends(get_db)):
    customer = db.query(models.Customer).filter(models.Customer.id == customer_id).first()
    if not customer:
        raise HTTPException(status_code=404, detail="Customer not found")
    return customer
