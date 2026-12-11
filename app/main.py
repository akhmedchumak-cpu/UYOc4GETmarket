import os
import json
import random
import string
import hashlib
import logging
from datetime import datetime, timedelta
from contextlib import asynccontextmanager
from typing import List, Optional
from email.mime.text import MIMEText
import smtplib

from fastapi import FastAPI, Request, Header, HTTPException, Depends, BackgroundTasks
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, EmailStr
from jose import jwt, JWTError

# ============ ЛОГИРОВАНИЕ ============
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("uyo")

# ============ НАСТРОЙКИ JWT ============
SECRET_KEY = "uyo-secret-key-2026-change-me"
ALGORITHM = "HS256"
TOKEN_EXPIRE_MINUTES = 60 * 24 * 7  # 7 дней

# ============ ПУТИ ============
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(BASE_DIR)
DATA_FILE = os.path.join(PROJECT_ROOT, "data.json")
STATIC_DIR = os.path.join(BASE_DIR, "static")
TEMPLATES_DIR = os.path.join(BASE_DIR, "templates")
os.makedirs(STATIC_DIR, exist_ok=True)

# ============ ТОВАРЫ ============
SAMPLE_PRODUCTS = [
    {"id": 1, "name": "Бейсболка UYO Black", "price": 29.99,
     "image": "/static/img/cap1.jpg", "images": ["/static/img/cap1.jpg", "/static/img/cap2.jpg"],
     "description": "Классическая бейсболка из хлопка с вышитым логотипом UYO.",
     "sizes": ["One Size"], "special": False},
    {"id": 2, "name": "Бейсболка C4 White", "price": 29.99,
     "image": "/static/img/cap2.jpg", "images": ["/static/img/cap2.jpg", "/static/img/cap1.jpg"],
     "description": "Светлая бейсболка для повседневного стиля.",
     "sizes": ["One Size"], "special": False},
    {"id": 3, "name": "Худи UYO Logo", "price": 99.99,
     "image": "/static/img/hoodie1.jpg", "images": ["/static/img/hoodie1.jpg", "/static/img/hoodie2.jpg"],
     "description": "Удобное худи из плотного трикотажа с мягким начёсом.",
     "sizes": ["S", "M", "L", "XL"], "special": False},
    {"id": 4, "name": "Худи Special Edition", "price": 109.99,
     "image": "/static/img/hoodie2.jpg", "images": ["/static/img/hoodie2.jpg", "/static/img/hoodie1.jpg"],
     "description": "Лимитированная серия с авторским принтом.",
     "sizes": ["S", "M", "L", "XL"], "special": True},
    {"id": 5, "name": "Футболка UYO Classic", "price": 49.99,
     "image": "/static/img/tshirt1.jpg", "images": ["/static/img/tshirt1.jpg", "/static/img/tshirt2.jpg"],
     "description": "Базовая футболка из 100% органического хлопка.",
     "sizes": ["S", "M", "L", "XL"], "special": False},
    {"id": 6, "name": "Футболка C4 Special", "price": 59.99,
     "image": "/static/img/tshirt2.jpg", "images": ["/static/img/tshirt2.jpg", "/static/img/tshirt1.jpg"],
     "description": "Футболка специального дропа с уникальным дизайном.",
     "sizes": ["S", "M", "L", "XL"], "special": True},
]

# ============ ХРАНИЛИЩЕ (JSON) ============
def load_data() -> dict:
    if os.path.exists(DATA_FILE):
        try:
            with open(DATA_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception as e:
            logger.error(f"Ошибка чтения data.json: {e}")
    return {"users": {}}

def save_data(data: dict):
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

# ============ JWT ============
def create_token(email: str) -> str:
    expire = datetime.utcnow() + timedelta(minutes=TOKEN_EXPIRE_MINUTES)
    return jwt.encode({"sub": email, "exp": expire}, SECRET_KEY, algorithm=ALGORITHM)

def get_current_user_email(authorization: Optional[str] = Header(None)) -> str:
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Не авторизован")
    token = authorization[7:]
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        return payload["sub"]
    except JWTError:
        raise HTTPException(status_code=401, detail="Неверный токен")

# ============ EMAIL ============
def send_email(to_email: str, subject: str, body: str):
    smtp_host = os.environ.get("SMTP_HOST")
    smtp_port = os.environ.get("SMTP_PORT", "465")
    smtp_user = os.environ.get("SMTP_USER")
    smtp_pass = os.environ.get("SMTP_PASS")

    if not (smtp_host and smtp_user and smtp_pass):
        logger.info(f"[EMAIL SIMULATION] To: {to_email}\nSubject: {subject}\n\n{body}")
        return

    try:
        msg = MIMEText(body, "plain", "utf-8")
        msg["Subject"] = subject
        msg["From"] = smtp_user
        msg["To"] = to_email
        with smtplib.SMTP_SSL(smtp_host, int(smtp_port)) as server:
            server.login(smtp_user, smtp_pass)
            server.sendmail(smtp_user, [to_email], msg.as_string())
        logger.info(f"Email отправлен на {to_email}")
    except Exception as e:
        logger.error(f"Ошибка отправки email: {e}")

# ============ ГЕНЕРАТОРЫ ============
def gen_order_number() -> str:
    chars = string.ascii_uppercase + string.digits
    return "".join(random.choices(chars, k=10))

def gen_cdek_track() -> str:
    return "".join(random.choices(string.digits, k=10))

# ============ Pydantic-модели ============
class OrderItem(BaseModel):
    product_id: int
    name: str
    image: str
    price: float
    size: str
    quantity: int

class OrderForm(BaseModel):
    cart: List[OrderItem]
    total: float
    email: EmailStr
    telegram: Optional[str] = None
    phone: str
    city: str
    address: str
    deliveryMethod: str
    pickupPoint: Optional[str] = None
    fullName: str
    inn: Optional[str] = None
    promocode: Optional[str] = None
    agree: bool
    paymentMethod: str

class RegisterForm(BaseModel):
    email: EmailStr
    phone: str
    password: str

class LoginForm(BaseModel):
    login: str
    password: str

class ResetForm(BaseModel):
    login: str

class ToggleFavForm(BaseModel):
    product_id: int

# ============ LIFESPAN ============
@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Сервер UYO запущен")
    yield
    logger.info("Сервер UYO остановлен")

app = FastAPI(
    title="UYO Store API",
    description="Личный мерч-магазин UYO / C4 GET MARKET",
    version="1.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.middleware("http")
async def log_requests(request: Request, call_next):
    logger.info(f"{request.method} {request.url}")
    response = await call_next(request)
    return response

app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")
templates = Jinja2Templates(directory=TEMPLATES_DIR)

# ============ АУТЕНТИФИКАЦИЯ ============
@app.post("/api/register")
async def register(form: RegisterForm):
    if len(form.password) < 8:
        raise HTTPException(400, "Пароль должен быть не менее 8 символов")
    data = load_data()
    if form.email in data["users"]:
        raise HTTPException(400, "Пользователь с таким email уже существует")
    for u in data["users"].values():
        if u.get("phone") == form.phone:
            raise HTTPException(400, "Пользователь с таким телефоном уже существует")
    data["users"][form.email] = {
        "email": form.email,
        "phone": form.phone,
        "password_hash": hashlib.sha256(form.password.encode()).hexdigest(),
        "created_at": datetime.utcnow().isoformat(),
        "discount": 5,
        "favorites": [],
        "orders": [],
    }
    save_data(data)
    token = create_token(form.email)
    user = data["users"][form.email]
    safe_user = {k: v for k, v in user.items() if k != "password_hash"}
    return {"token": token, "user": safe_user}

@app.post("/api/login")
async def login(form: LoginForm):
    data = load_data()
    user = None
    if form.login in data["users"]:
        user = data["users"][form.login]
    else:
        for u in data["users"].values():
            if u.get("phone") == form.login:
                user = u
                break
    if not user:
        raise HTTPException(401, "Пользователь не найден")
    if user["password_hash"] != hashlib.sha256(form.password.encode()).hexdigest():
        raise HTTPException(401, "Неверный пароль")
    token = create_token(user["email"])
    safe_user = {k: v for k, v in user.items() if k != "password_hash"}
    return {"token": token, "user": safe_user}

@app.get("/api/me")
async def get_me(email: str = Depends(get_current_user_email)):
    data = load_data()
    user = data["users"].get(email)
    if not user:
        raise HTTPException(404, "Пользователь не найден")
    return {k: v for k, v in user.items() if k != "password_hash"}

@app.post("/api/password-reset-request")
async def password_reset_request(form: ResetForm, background_tasks: BackgroundTasks):
    data = load_data()
    user = None
    if form.login in data["users"]:
        user = data["users"][form.login]
    else:
        for u in data["users"].values():
            if u.get("phone") == form.login:
                user = u
                break
    if user:
        code = "".join(random.choices(string.digits, k=6))
        body = (
            f"Здравствуйте!\n\n"
            f"Вы запросили восстановление доступа к UYO / C4 GET MARKET.\n"
            f"Ваш код восстановления: {code}\n\n"
            f"Если вы не запрашивали это — просто проигнорируйте письмо.\n"
        )
        background_tasks.add_task(send_email, user["email"], "Восстановление доступа UYO", body)
        logger.info(f"[RESET] {user['email']} -> код {code}")
    return {"message": "Если аккаунт существует, код отправлен"}

# ============ ИЗБРАННОЕ ============
@app.get("/api/favorites")
async def get_favorites(email: str = Depends(get_current_user_email)):
    data = load_data()
    user = data["users"].get(email)
    if not user:
        raise HTTPException(404)
    fav_ids = user.get("favorites", [])
    products = [p for p in SAMPLE_PRODUCTS if p["id"] in fav_ids]
    return {"favorites": products}

@app.post("/api/favorites/toggle")
async def toggle_favorite(form: ToggleFavForm, email: str = Depends(get_current_user_email)):
    data = load_data()
    user = data["users"].get(email)
    if not user:
        raise HTTPException(404)
    favs = user.get("favorites", [])
    if form.product_id in favs:
        favs.remove(form.product_id)
    else:
        favs.append(form.product_id)
    user["favorites"] = favs
    save_data(data)
    products = [p for p in SAMPLE_PRODUCTS if p["id"] in favs]
    return {"favorites": products}

# ============ СТРАНИЦЫ ============
@app.get("/", response_class=HTMLResponse)
async def landing(request: Request):
    return templates.TemplateResponse("landing.html", {
        "request": request,
        "products": SAMPLE_PRODUCTS,
        "products_json": json.dumps(SAMPLE_PRODUCTS, ensure_ascii=False),
    })

@app.get("/catalog", response_class=HTMLResponse)
async def catalog_page(request: Request, filter: str = "all"):
    products = [p for p in SAMPLE_PRODUCTS if p["special"]] if filter == "special" else SAMPLE_PRODUCTS
    return templates.TemplateResponse("catalog.html", {
        "request": request,
        "products": products,
        "filter": filter,
        "products_json": json.dumps(products, ensure_ascii=False),
    })

@app.get("/product/{product_id}", response_class=HTMLResponse)
async def product_detail(request: Request, product_id: int):
    product = next((p for p in SAMPLE_PRODUCTS if p["id"] == product_id), None)
    if not product:
        return HTMLResponse("Товар не найден", status_code=404)
    return templates.TemplateResponse("product.html", {"request": request, "product": product})

@app.get("/cart", response_class=HTMLResponse)
async def cart_page(request: Request):
    return templates.TemplateResponse("cart.html", {"request": request, "items": []})

@app.get("/favorites", response_class=HTMLResponse)
async def favorites_page(request: Request):
    return templates.TemplateResponse("favorites.html", {"request": request})

@app.get("/account", response_class=HTMLResponse)
async def account_page(request: Request):
    return templates.TemplateResponse("account.html", {"request": request})

@app.get("/reset-password", response_class=HTMLResponse)
async def reset_password_page(request: Request):
    return templates.TemplateResponse("reset_password.html", {"request": request})

@app.get("/buyers", response_class=HTMLResponse)
async def buyers_info(request: Request):
    content = """
    <h2>Доставка</h2>
    <p>Доставка осуществляется транспортной компанией СДЭК до пункта выдачи или курьером до двери.</p>
    <ul>
        <li>Срок доставки: от 3 дней в зависимости от региона.</li>
        <li>Стоимость рассчитывается при оформлении заказа.</li>
    </ul>
    <h2>Оплата</h2>
    <ul>
        <li>Банковской картой (Visa, MasterCard, МИР) через защищённый платёжный шлюз.</li>
        <li>Долями от Т-Банка: делите платёж на несколько частей без переплат.</li>
    </ul>
    <h2>Возврат</h2>
    <p>Возврат возможен в течение 7 дней с момента получения.</p>
    <ul>
        <li>Обратная доставка — за счёт покупателя.</li>
        <li>При подтверждённом браке стоимость возвращается на карту в течение 10 рабочих дней.</li>
        <li>При возврате «не подошёл размер» — изделие должно быть в исходном виде.</li>
    </ul>
    """
    return templates.TemplateResponse("info.html", {"request": request, "title": "Покупателям", "content": content})

@app.get("/contacts", response_class=HTMLResponse)
async def contacts_page(request: Request):
    content = """
    <h2>Наши контакты</h2>
    <p><strong>Адрес шоурума:</strong> г. Владимир, ул. Дворянская, 10</p>
    <p><strong>Телефон:</strong> +7 999 193 99 01 (доб. 4010)</p>
    <p><strong>Почта:</strong> uyoartgallery@gmail.com (пн–пт 10:00–18:00)</p>
    <p><strong>Telegram поддержки:</strong> @uyosupport_bot (ответ 1–2 дня)</p>
    <p><strong>ИП Чумак Никита Ильич</strong></p>
    <p>ИНН 332801123456</p>
    """
    return templates.TemplateResponse("info.html", {"request": request, "title": "Контакты", "content": content})

@app.get("/offer", response_class=HTMLResponse)
async def offer_page(request: Request):
    content = """
    <h2>Публичная оферта</h2>
    <p>Настоящий документ является официальным предложением ИП Чумак Никита Ильич заключить договор купли-продажи товара.</p>
    <ol>
        <li><strong>Предмет договора:</strong> Продавец обязуется передать товар, Покупатель — принять и оплатить.</li>
        <li><strong>Цена и оплата:</strong> указана на сайте.</li>
        <li><strong>Доставка:</strong> по выбранному способу при оформлении.</li>
        <li><strong>Возврат:</strong> по правилам раздела «Покупателям».</li>
        <li><strong>Персональные данные:</strong> обрабатываются согласно политике конфиденциальности.</li>
    </ol>
    """
    return templates.TemplateResponse("info.html", {"request": request, "title": "Публичная оферта", "content": content})

@app.get("/privacy", response_class=HTMLResponse)
async def privacy_page(request: Request):
    content = """
    <h2>Политика конфиденциальности UYO (C4 GET MARKET)</h2>
    <h3>1. Какие данные мы собираем?</h3>
    <ul>
        <li>ФИО, контактные данные (email, телефон, Telegram), адрес доставки.</li>
        <li>История заказов, содержимое корзины и избранного.</li>
    </ul>
    <h3>2. Как мы используем данные?</h3>
    <ul>
        <li>Оформление и выполнение заказов.</li>
        <li>Связь по вопросам заказа.</li>
        <li>Рассылка (при согласии).</li>
    </ul>
    <h3>3. Передача третьим лицам</h3>
    <p>Кроме случаев, предусмотренных законом, и перевозчику СДЭК — данные не передаются.</p>
    <h3>4. Ваши права</h3>
    <p>Запросить уточнение или удаление: uyoartgallery@gmail.com.</p>
    """
    return templates.TemplateResponse("info.html", {"request": request, "title": "Конфиденциальность", "content": content})

@app.get("/checkout", response_class=HTMLResponse)
async def checkout_page(request: Request):
    return templates.TemplateResponse("checkout.html", {"request": request})

# ============ ОФОРМЛЕНИЕ ЗАКАЗА ============
@app.post("/checkout")
async def process_checkout(
    order: OrderForm,
    background_tasks: BackgroundTasks,
    authorization: Optional[str] = Header(None),
):
    user_email = None
    if authorization and authorization.startswith("Bearer "):
        try:
            payload = jwt.decode(authorization[7:], SECRET_KEY, algorithms=[ALGORITHM])
            user_email = payload["sub"]
        except JWTError:
            pass

    order_number = gen_order_number()
    cdek_track = gen_cdek_track()

    data = load_data()
    discount = 5
    user = None
    if user_email and user_email in data["users"]:
        user = data["users"][user_email]
        discount = user.get("discount", 5)

    subtotal = round(order.total, 2)
    final_total = round(subtotal * (1 - discount / 100), 2)

    order_record = {
        "id": order_number,
        "date": datetime.utcnow().isoformat(),
        "items": [item.dict() for item in order.cart],
        "subtotal": subtotal,
        "discount_percent": discount,
        "total": final_total,
        "status": "СОЗДАН",
        "cdek_track": cdek_track,
        "email": order.email,
        "phone": order.phone,
        "fullName": order.fullName,
        "city": order.city,
        "address": order.address,
        "deliveryMethod": order.deliveryMethod,
        "paymentMethod": order.paymentMethod,
    }

    if user:
        user.setdefault("orders", []).append(order_record)
        qualifying = [o for o in user["orders"] if o.get("subtotal", 0) >= 99]
        user["discount"] = 15 if len(qualifying) >= 5 else 5
        save_data(data)

    # Письмо
    body_lines = [
        f"Здравствуйте, {order.fullName}!",
        "",
        "Ваш заказ успешно оформлен.",
        "",
        f"Номер заказа: {order_number}",
        f"Трек-номер СДЭК: {cdek_track}",
        "",
        "Состав заказа:",
    ]
    for item in order.cart:
        body_lines.append(
            f"  - {item.name} (размер {item.size}) × {item.quantity} = ${round(item.price * item.quantity, 2)}"
        )
    body_lines += [
        "",
        f"Сумма без скидки: ${subtotal}",
        f"Скидка по программе лояльности: {discount}%",
        f"Итого к оплате: ${final_total}",
        "",
        f"Доставка: {order.deliveryMethod}",
        f"Адрес: {order.city}, {order.address}",
        f"Оплата: {order.paymentMethod}",
        "",
        "Спасибо за покупку!",
        "UYO / C4 GET MARKET",
    ]
    background_tasks.add_task(
        send_email, order.email, f"Заказ {order_number} оформлен", "\n".join(body_lines)
    )
    logger.info(f"НОВЫЙ ЗАКАЗ {order_number} для {order.email}")

    return {
        "order_number": order_number,
        "cdek_track": cdek_track,
        "total": final_total,
        "discount": discount,
    }

@app.get("/order-success", response_class=HTMLResponse)
async def order_success(request: Request, number: str = "", track: str = ""):
    return templates.TemplateResponse("order_success.html", {
        "request": request,
        "order_number": number,
        "cdek_track": track,
    })