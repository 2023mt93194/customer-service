from fastapi import FastAPI, HTTPException, Depends, Query
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from contextlib import asynccontextmanager
import logging
from datetime import datetime
from typing import Optional

from database import engine, Base, get_db
from models import Customer
from schemas import (
    CustomerCreate,
    CustomerUpdate,
    CustomerResponse,
    CustomerListResponse,
    HealthResponse
)

logging.basicConfig(
    level=logging.INFO,
    format='{"timestamp": "%(asctime)s", "level": "%(levelname)s", "message": "%(message)s", "service": "customer-service"}'
)
logger = logging.getLogger(__name__)

@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    logger.info("Database tables created successfully")
    yield
    logger.info("Shutting down customer service")

app = FastAPI(
    title="Customer Service",
    description="Microservice for customer profiles and KYC management",
    version="1.0.0",
    lifespan=lifespan
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/health", response_model=HealthResponse)
async def health_check():
    return {
        "status": "healthy",
        "service": "customer-service",
        "timestamp": datetime.utcnow().isoformat()
    }

@app.post("/api/v1/customers", response_model=CustomerResponse, status_code=201)
async def create_customer(
    customer: CustomerCreate,
    db: Session = Depends(get_db)
):
    try:
        logger.info(f'{{"action": "create_customer", "email": "{customer.email}"}}')
        
        existing = db.query(Customer).filter(
            (Customer.email == customer.email) | (Customer.phone == customer.phone)
        ).first()
        
        if existing:
            raise HTTPException(status_code=400, detail="Customer with this email or phone already exists")
        
        db_customer = Customer(**customer.model_dump())
        db.add(db_customer)
        db.commit()
        db.refresh(db_customer)
        
        logger.info(f'{{"action": "customer_created", "customer_id": "{db_customer.customer_id}"}}')
        return db_customer
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f'{{"action": "create_customer_failed", "error": "{str(e)}"}}')
        db.rollback()
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/v1/customers/{customer_id}", response_model=CustomerResponse)
async def get_customer(
    customer_id: str,
    db: Session = Depends(get_db)
):
    try:
        customer = db.query(Customer).filter(Customer.customer_id == customer_id).first()
        if not customer:
            raise HTTPException(status_code=404, detail="Customer not found")
        return customer
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f'{{"action": "get_customer_failed", "error": "{str(e)}"}}')
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/v1/customers", response_model=CustomerListResponse)
async def list_customers(
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    kyc_status: Optional[str] = None,
    db: Session = Depends(get_db)
):
    try:
        query = db.query(Customer)
        
        if kyc_status:
            query = query.filter(Customer.kyc_status == kyc_status)
        
        total = query.count()
        customers = query.offset(skip).limit(limit).all()
        
        return CustomerListResponse(
            customers=customers,
            total=total,
            skip=skip,
            limit=limit
        )
    except Exception as e:
        logger.error(f'{{"action": "list_customers_failed", "error": "{str(e)}"}}')
        raise HTTPException(status_code=500, detail=str(e))

@app.put("/api/v1/customers/{customer_id}", response_model=CustomerResponse)
async def update_customer(
    customer_id: str,
    customer_update: CustomerUpdate,
    db: Session = Depends(get_db)
):
    try:
        customer = db.query(Customer).filter(Customer.customer_id == customer_id).first()
        if not customer:
            raise HTTPException(status_code=404, detail="Customer not found")
        
        update_data = customer_update.model_dump(exclude_unset=True)
        for field, value in update_data.items():
            setattr(customer, field, value)
        
        db.commit()
        db.refresh(customer)
        
        logger.info(f'{{"action": "customer_updated", "customer_id": "{customer_id}"}}')
        return customer
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f'{{"action": "update_customer_failed", "error": "{str(e)}"}}')
        db.rollback()
        raise HTTPException(status_code=500, detail=str(e))

@app.patch("/api/v1/customers/{customer_id}/kyc", response_model=CustomerResponse)
async def update_kyc_status(
    customer_id: str,
    kyc_status: str = Query(..., regex="^(PENDING|VERIFIED|REJECTED)$"),
    db: Session = Depends(get_db)
):
    try:
        customer = db.query(Customer).filter(Customer.customer_id == customer_id).first()
        if not customer:
            raise HTTPException(status_code=404, detail="Customer not found")
        
        customer.kyc_status = kyc_status
        db.commit()
        db.refresh(customer)
        
        logger.info(f'{{"action": "kyc_updated", "customer_id": "{customer_id}", "kyc_status": "{kyc_status}"}}')
        return customer
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f'{{"action": "update_kyc_failed", "error": "{str(e)}"}}')
        db.rollback()
        raise HTTPException(status_code=500, detail=str(e))

@app.delete("/api/v1/customers/{customer_id}")
async def delete_customer(
    customer_id: str,
    db: Session = Depends(get_db)
):
    try:
        customer = db.query(Customer).filter(Customer.customer_id == customer_id).first()
        if not customer:
            raise HTTPException(status_code=404, detail="Customer not found")
        
        db.delete(customer)
        db.commit()
        
        logger.info(f'{{"action": "customer_deleted", "customer_id": "{customer_id}"}}')
        return {"message": "Customer deleted successfully"}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f'{{"action": "delete_customer_failed", "error": "{str(e)}"}}')
        db.rollback()
        raise HTTPException(status_code=500, detail=str(e))

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8001)