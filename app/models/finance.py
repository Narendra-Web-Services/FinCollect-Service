from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


PaymentType = Literal["daily", "weekly", "monthly", "yearly"]
InstallmentStatus = Literal["paid", "partial", "skipped", "pending"]


class VillageCreate(BaseModel):
    name: str = Field(min_length=2)
    day: str = Field(min_length=3)


class VillageUpdate(BaseModel):
    name: str = Field(min_length=2)
    day: str = Field(min_length=3)


class VillagePublic(BaseModel):
    id: str
    owner_user_id: str
    name: str
    day: str
    customer_count: int = 0


class CustomerCreate(BaseModel):
    full_name: str = Field(min_length=2)
    address: str = Field(min_length=5)
    amount_lent: float = Field(gt=0)
    payment_type: PaymentType
    installment_amount: float = Field(gt=0)
    installment_count: int = Field(gt=0)
    phone_number: str = Field(min_length=8)
    image_url: str | None = None
    aadhar_number: str = Field(min_length=6)
    aadhar_image_url: str | None = None


class CustomerUpdate(CustomerCreate):
    pass


class CustomerPublic(BaseModel):
    id: str
    owner_user_id: str
    village_id: str
    full_name: str
    address: str
    amount_lent: float
    payment_type: PaymentType
    installment_amount: float
    installment_count: int
    phone_number: str
    image_url: str | None = None
    aadhar_number: str
    aadhar_image_url: str | None = None
    external_customer_id: str


class InstallmentCalendarEntry(BaseModel):
    due_date: date
    amount_due: float
    amount_paid: float
    status: InstallmentStatus


class CustomerDetailResponse(BaseModel):
    customer: CustomerPublic
    installments_paid: int
    installments_left: int
    installments_skipped: int
    calendar: list[InstallmentCalendarEntry]


class InstallmentInDB(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    id: str = Field(alias="_id")
    owner_user_id: str
    customer_id: str
    village_id: str
    due_date: datetime
    amount_due: float
    amount_paid: float = 0
    status: InstallmentStatus = "pending"


class VillageInDB(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    id: str = Field(alias="_id")
    owner_user_id: str
    name: str
    day: str
    created_at: datetime
    updated_at: datetime


class CustomerInDB(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    id: str = Field(alias="_id")
    owner_user_id: str
    village_id: str
    full_name: str
    address: str
    amount_lent: float
    payment_type: PaymentType
    installment_amount: float
    installment_count: int
    phone_number: str
    image_url: str | None = None
    aadhar_number: str
    aadhar_image_url: str | None = None
    external_customer_id: str
    created_at: datetime
    updated_at: datetime
