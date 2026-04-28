from fastapi import APIRouter, Depends, HTTPException, status
from pymongo.collection import Collection

from app.api.deps import get_installment_collection, get_user_collection, get_village_collection
from app.core.security import create_access_token, hash_password
from app.models.user import AuthResponse, RegisterRequest, UserPublic

router = APIRouter(prefix="/register", tags=["register"])


@router.post("", response_model=AuthResponse, status_code=status.HTTP_201_CREATED)
def register(
    payload: RegisterRequest,
    collection: Collection = Depends(get_user_collection),
    village_collection: Collection = Depends(get_village_collection),
) -> AuthResponse:
    email = payload.email.strip().lower()
    phone_number = payload.phone_number.strip()

    existing_user = collection.find_one(
        {
            "email": email,
            "phone_number": phone_number,
        }
    )
    if existing_user is not None:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="User already exists")

    user_document = {
        "_id": payload.user_id.strip(),
        "full_name": payload.full_name.strip(),
        "email": email,
        "phone_number": phone_number,
        "role": payload.role,
        "has_subscription": False,
        "hashed_password": hash_password(payload.password),
    }
    collection.insert_one(user_document)

    village_collection.insert_one(
        {
            "_id": f"vil-{payload.user_id.strip().lower()}",
            "owner_user_id": payload.user_id.strip(),
            "name": "Default Village",
            "day": "Monday",
            "created_at": __import__("datetime").datetime.now(__import__("datetime").UTC),
            "updated_at": __import__("datetime").datetime.now(__import__("datetime").UTC),
        }
    )

    access_token = create_access_token(user_document["_id"])
    return AuthResponse(
        access_token=access_token,
        user=UserPublic(
            id=user_document["_id"],
            full_name=user_document["full_name"],
            email=user_document["email"],
            phone_number=user_document["phone_number"],
            role=user_document["role"],
            has_subscription=user_document["has_subscription"],
        ),
    )