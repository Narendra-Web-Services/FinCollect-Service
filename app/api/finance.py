from datetime import UTC, datetime, timedelta
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, status
from pymongo.collection import Collection

from app.api.deps import (
    get_current_user,
    get_customer_collection,
    get_installment_collection,
    get_village_collection,
)
from app.models.finance import (
    CustomerCreate,
    CustomerDetailResponse,
    CustomerPublic,
    CustomerUpdate,
    InstallmentCalendarEntry,
    VillageCreate,
    VillagePublic,
    VillageUpdate,
)
from app.models.user import UserInDB

router = APIRouter(tags=["finance"])


def _serialize_village(document: dict, customer_count: int = 0) -> VillagePublic:
    return VillagePublic(
        id=str(document["_id"]),
        owner_user_id=document["owner_user_id"],
        name=document["name"],
        day=document["day"],
        customer_count=customer_count,
    )


def _serialize_customer(document: dict) -> CustomerPublic:
    return CustomerPublic(
        id=str(document["_id"]),
        owner_user_id=document["owner_user_id"],
        village_id=document["village_id"],
        full_name=document["full_name"],
        address=document["address"],
        amount_lent=float(document["amount_lent"]),
        payment_type=document["payment_type"],
        installment_amount=float(document["installment_amount"]),
        installment_count=int(document["installment_count"]),
        phone_number=document["phone_number"],
        image_url=document.get("image_url"),
        aadhar_number=document["aadhar_number"],
        aadhar_image_url=document.get("aadhar_image_url"),
        external_customer_id=document["external_customer_id"],
    )


def _installment_delta(payment_type: str) -> timedelta:
    if payment_type == "daily":
        return timedelta(days=1)
    if payment_type == "weekly":
        return timedelta(days=7)
    if payment_type == "monthly":
        return timedelta(days=30)
    return timedelta(days=365)


def _create_installments_for_customer(
    owner_user_id: str,
    village_id: str,
    customer_id: str,
    payment_type: str,
    installment_amount: float,
    installment_count: int,
    installment_collection: Collection,
) -> None:
    now = datetime.now(UTC)
    step = _installment_delta(payment_type)
    documents = []

    for index in range(installment_count):
        documents.append(
            {
                "_id": f"ins-{uuid4().hex[:16]}",
                "owner_user_id": owner_user_id,
                "customer_id": customer_id,
                "village_id": village_id,
                "due_date": now + step * index,
                "amount_due": installment_amount,
                "amount_paid": 0.0,
                "status": "pending",
            }
        )

    if documents:
        installment_collection.insert_many(documents)


@router.get("/villages", response_model=list[VillagePublic])
def list_villages(
    current_user: UserInDB = Depends(get_current_user),
    village_collection: Collection = Depends(get_village_collection),
    customer_collection: Collection = Depends(get_customer_collection),
) -> list[VillagePublic]:
    villages = list(village_collection.find({"owner_user_id": current_user.id}).sort("day", 1))
    results: list[VillagePublic] = []

    for village in villages:
        customer_count = customer_collection.count_documents({
            "owner_user_id": current_user.id,
            "village_id": str(village["_id"]),
        })
        results.append(_serialize_village(village, customer_count))

    return results


@router.post("/villages", response_model=VillagePublic, status_code=status.HTTP_201_CREATED)
def create_village(
    payload: VillageCreate,
    current_user: UserInDB = Depends(get_current_user),
    village_collection: Collection = Depends(get_village_collection),
) -> VillagePublic:
    now = datetime.now(UTC)
    document = {
        "_id": f"vil-{uuid4().hex[:12]}",
        "owner_user_id": current_user.id,
        "name": payload.name.strip(),
        "day": payload.day.strip(),
        "created_at": now,
        "updated_at": now,
    }
    village_collection.insert_one(document)
    return _serialize_village(document)


@router.put("/villages/{village_id}", response_model=VillagePublic)
def update_village(
    village_id: str,
    payload: VillageUpdate,
    current_user: UserInDB = Depends(get_current_user),
    village_collection: Collection = Depends(get_village_collection),
    customer_collection: Collection = Depends(get_customer_collection),
) -> VillagePublic:
    result = village_collection.find_one_and_update(
        {"_id": village_id, "owner_user_id": current_user.id},
        {"$set": {"name": payload.name.strip(), "day": payload.day.strip(), "updated_at": datetime.now(UTC)}},
        return_document=True,
    )
    if result is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Village not found")
    customer_count = customer_collection.count_documents({"owner_user_id": current_user.id, "village_id": village_id})
    return _serialize_village(result, customer_count)


@router.delete("/villages/{village_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_village(
    village_id: str,
    current_user: UserInDB = Depends(get_current_user),
    village_collection: Collection = Depends(get_village_collection),
    customer_collection: Collection = Depends(get_customer_collection),
    installment_collection: Collection = Depends(get_installment_collection),
) -> None:
    customer_ids = [doc["_id"] for doc in customer_collection.find({"owner_user_id": current_user.id, "village_id": village_id}, {"_id": 1})]
    if customer_ids:
        installment_collection.delete_many({"owner_user_id": current_user.id, "customer_id": {"$in": customer_ids}})
        customer_collection.delete_many({"owner_user_id": current_user.id, "village_id": village_id})

    result = village_collection.delete_one({"_id": village_id, "owner_user_id": current_user.id})
    if result.deleted_count == 0:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Village not found")


@router.get("/villages/{village_id}/customers", response_model=list[CustomerPublic])
def list_customers_for_village(
    village_id: str,
    current_user: UserInDB = Depends(get_current_user),
    customer_collection: Collection = Depends(get_customer_collection),
) -> list[CustomerPublic]:
    documents = customer_collection.find({"owner_user_id": current_user.id, "village_id": village_id}).sort("created_at", -1)
    return [_serialize_customer(document) for document in documents]


@router.post("/villages/{village_id}/customers", response_model=CustomerPublic, status_code=status.HTTP_201_CREATED)
def create_customer(
    village_id: str,
    payload: CustomerCreate,
    current_user: UserInDB = Depends(get_current_user),
    village_collection: Collection = Depends(get_village_collection),
    customer_collection: Collection = Depends(get_customer_collection),
    installment_collection: Collection = Depends(get_installment_collection),
) -> CustomerPublic:
    village = village_collection.find_one({"_id": village_id, "owner_user_id": current_user.id})
    if village is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Village not found")

    now = datetime.now(UTC)
    customer_id = f"cus-{uuid4().hex[:12]}"
    document = {
        "_id": customer_id,
        "owner_user_id": current_user.id,
        "village_id": village_id,
        "full_name": payload.full_name.strip(),
        "address": payload.address.strip(),
        "amount_lent": float(payload.amount_lent),
        "payment_type": payload.payment_type,
        "installment_amount": float(payload.installment_amount),
        "installment_count": int(payload.installment_count),
        "phone_number": payload.phone_number.strip(),
        "image_url": payload.image_url,
        "aadhar_number": payload.aadhar_number.strip(),
        "aadhar_image_url": payload.aadhar_image_url,
        "external_customer_id": f"{current_user.id}-{uuid4().hex[:6].upper()}",
        "created_at": now,
        "updated_at": now,
    }
    customer_collection.insert_one(document)
    _create_installments_for_customer(
        current_user.id,
        village_id,
        customer_id,
        payload.payment_type,
        float(payload.installment_amount),
        int(payload.installment_count),
        installment_collection,
    )
    return _serialize_customer(document)


@router.get("/customers/{customer_id}", response_model=CustomerDetailResponse)
def get_customer_detail(
    customer_id: str,
    current_user: UserInDB = Depends(get_current_user),
    customer_collection: Collection = Depends(get_customer_collection),
    installment_collection: Collection = Depends(get_installment_collection),
) -> CustomerDetailResponse:
    customer = customer_collection.find_one({"_id": customer_id, "owner_user_id": current_user.id})
    if customer is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Customer not found")

    installments = list(installment_collection.find({"owner_user_id": current_user.id, "customer_id": customer_id}).sort("due_date", 1))
    paid = sum(1 for item in installments if item["status"] == "paid")
    skipped = sum(1 for item in installments if item["status"] == "skipped")
    left = sum(1 for item in installments if item["status"] in {"pending", "partial"})

    return CustomerDetailResponse(
        customer=_serialize_customer(customer),
        installments_paid=paid,
        installments_left=left,
        installments_skipped=skipped,
        calendar=[
            InstallmentCalendarEntry(
                due_date=item["due_date"].date(),
                amount_due=float(item["amount_due"]),
                amount_paid=float(item.get("amount_paid", 0)),
                status=item["status"],
            )
            for item in installments
        ],
    )


@router.put("/customers/{customer_id}", response_model=CustomerPublic)
def update_customer(
    customer_id: str,
    payload: CustomerUpdate,
    current_user: UserInDB = Depends(get_current_user),
    customer_collection: Collection = Depends(get_customer_collection),
    installment_collection: Collection = Depends(get_installment_collection),
) -> CustomerPublic:
    existing = customer_collection.find_one({"_id": customer_id, "owner_user_id": current_user.id})
    if existing is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Customer not found")

    update_document = {
        "full_name": payload.full_name.strip(),
        "address": payload.address.strip(),
        "amount_lent": float(payload.amount_lent),
        "payment_type": payload.payment_type,
        "installment_amount": float(payload.installment_amount),
        "installment_count": int(payload.installment_count),
        "phone_number": payload.phone_number.strip(),
        "image_url": payload.image_url,
        "aadhar_number": payload.aadhar_number.strip(),
        "aadhar_image_url": payload.aadhar_image_url,
        "updated_at": datetime.now(UTC),
    }

    customer_collection.update_one({"_id": customer_id, "owner_user_id": current_user.id}, {"$set": update_document})

    if (
        existing["payment_type"] != payload.payment_type
        or float(existing["installment_amount"]) != float(payload.installment_amount)
        or int(existing["installment_count"]) != int(payload.installment_count)
    ):
        installment_collection.delete_many({"owner_user_id": current_user.id, "customer_id": customer_id, "status": {"$in": ["pending", "partial", "skipped"]}})
        _create_installments_for_customer(
            current_user.id,
            existing["village_id"],
            customer_id,
            payload.payment_type,
            float(payload.installment_amount),
            int(payload.installment_count),
            installment_collection,
        )

    document = customer_collection.find_one({"_id": customer_id, "owner_user_id": current_user.id})
    return _serialize_customer(document)


@router.delete("/customers/{customer_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_customer(
    customer_id: str,
    current_user: UserInDB = Depends(get_current_user),
    customer_collection: Collection = Depends(get_customer_collection),
    installment_collection: Collection = Depends(get_installment_collection),
) -> None:
    installment_collection.delete_many({"owner_user_id": current_user.id, "customer_id": customer_id})
    result = customer_collection.delete_one({"_id": customer_id, "owner_user_id": current_user.id})
    if result.deleted_count == 0:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Customer not found")