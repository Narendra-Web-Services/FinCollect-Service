from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class LoginRequest(BaseModel):
    identifier: str = Field(min_length=3, description="Email address or phone number")
    password: str = Field(min_length=6)


class RegisterRequest(BaseModel):
    user_id: str = Field(min_length=3)
    full_name: str = Field(min_length=2)
    email: EmailStr
    phone_number: str = Field(min_length=8)
    password: str = Field(min_length=6)
    role: Literal["admin", "customer"] = "customer"


class UserPublic(BaseModel):
    id: str
    full_name: str
    email: EmailStr
    phone_number: str
    role: Literal["admin", "customer"]
    has_subscription: bool = False


class AuthResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserPublic


class DashboardCard(BaseModel):
    title: str
    value: str
    description: str


class DashboardSummaryMetric(BaseModel):
    label: str
    value: str
    trend: str
    tone: Literal["positive", "negative", "neutral"]


class DashboardDailyCard(BaseModel):
    day: str
    invested: str
    returns: str
    profit_or_loss: str
    tone: Literal["positive", "negative", "neutral"]


class DashboardResponse(BaseModel):
    message: str
    user_id: str
    role: Literal["admin", "customer"]
    has_subscription: bool
    summary: list[DashboardSummaryMetric]
    daily_cards: list[DashboardDailyCard]


class UserInDB(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    id: str = Field(alias="_id")
    full_name: str
    email: EmailStr
    phone_number: str
    role: Literal["admin", "customer"]
    has_subscription: bool = False
    hashed_password: str

    @classmethod
    def from_mongo(cls, document: dict[str, Any]) -> "UserInDB":
        payload = {**document, "_id": str(document["_id"])}
        return cls.model_validate(payload)
