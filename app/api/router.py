from fastapi import APIRouter
from app.api.endpoints import auth, catalog, cart, favorites, admin, user

api_router = APIRouter()
api_router.include_router(auth.router, prefix='/auth', tags=['auth'])
api_router.include_router(user.router, prefix='/users', tags=['users'])
api_router.include_router(catalog.router, prefix='/products', tags=['catalog'])
api_router.include_router(cart.router, prefix='/cart', tags=['cart'])
api_router.include_router(favorites.router, prefix='/favorites', tags=['favorites'])
api_router.include_router(admin.router, prefix='/admin', tags=['admin'])
