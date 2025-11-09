from sqlalchemy import Column, String, DateTime
from sqlalchemy.sql import func
from database import Base
import uuid

class Customer(Base):
    __tablename__ = "customers"

    customer_id = Column(String(50), primary_key=True, default=lambda: f"CUST{str(uuid.uuid4())[:8].upper()}")
    name = Column(String(255), nullable=False)
    email = Column(String(255), unique=True, nullable=False, index=True)
    phone = Column(String(20), unique=True, nullable=False, index=True)
    kyc_status = Column(String(20), nullable=False, default="PENDING")
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    def __repr__(self):
        return f"<Customer(customer_id={self.customer_id}, name={self.name}, kyc_status={self.kyc_status})>"