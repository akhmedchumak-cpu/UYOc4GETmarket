@router.post("/cart/items")
async def add_to_cart(item: CartItemCreate, user: current_user_dep, db=Depends(get_async_db)):
    cart_item = await crud.add_cart_item(db, user.id, item.product_id, item.size, item.quantity)
    return cart_item