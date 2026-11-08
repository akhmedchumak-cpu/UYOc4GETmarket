from fastapi import APIRouter, Depends, HTTPException, status
from app.schemas.auth import UserCreate, Token
router = APIRouter()

@router.post("/register", response_model=Token, summary="Регистрация нового пользователя")
async def register(
    user_in: UserCreate,
    db: AsyncSession = Depends(get_async_db)
):
    """Создаёт учётную запись и возвращает пару токенов."""
    existing = await crud.get_user_by_email(db, user_in.email)
    if existing:
        raise HTTPException(status_code=400, detail="Email already registered")
    user = await crud.create_user(db, user_in)
    access_token = create_access_token({"sub": str(user.id)})
    return {"access_token": access_token, "token_type": "bearer"}