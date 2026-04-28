from fastapi import APIRouter, Depends, HTTPException, status
from pymongo.collection import Collection

from app.api.deps import get_user_collection
from app.core.security import create_access_token, verify_password
from app.models.user import AuthResponse, LoginRequest, UserInDB, UserPublic

router = APIRouter(prefix="/login", tags=["login"])


@router.post("", response_model=AuthResponse)
def login(payload: LoginRequest, collection: Collection = Depends(get_user_collection)) -> AuthResponse:
    identifier = payload.identifier.strip().lower()
    document = collection.find_one(
        {
            "$or": [
                {"email": identifier},
                {"phone_number": payload.identifier.strip()},
            ]
        }
    )
    if document is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")

    user = UserInDB.from_mongo(document)
    if not verify_password(payload.password, user.hashed_password):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")

    token = create_access_token(user.id)
    return AuthResponse(
        access_token=token,
        user=UserPublic(
            id=user.id,
            full_name=user.full_name,
            email=user.email,
            phone_number=user.phone_number,
            role=user.role,
            has_subscription=user.has_subscription,
        ),
    )