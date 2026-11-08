import os
import random
import json
import logging
from contextlib import asynccontextmanager
from typing import List, Optional
from fastapi import FastAPI, Request
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, EmailStr

# Логирование
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("uyo")

# Тестовые данные товаров
SAMPLE_PRODUCTS = [
    {
        "id": 1,
        "name": "Бейсболка UYO Black",
        "price": 29.99,
        "image": "/static/img/cap1.jpg",
        "images": ["/static/img/cap1.jpg", "/static/img/cap2.jpg"],
        "description": "Классическая бейсболка из хлопка с вышитым логотипом UYO.",
        "sizes": ["One Size"],
        "special": False
    },
    {
        "id": 2,
        "name": "Бейсболка C4 White",
        "price": 29.99,
        "image": "/static/img/cap2.jpg",
        "images": ["/static/img/cap2.jpg", "/static/img/cap1.jpg"],
        "description": "Светлая бейсболка для повседневного стиля.",
        "sizes": ["One Size"],
        "special": False
    },
    {
        "id": 3,
        "name": "Худи UYO Logo",
        "price": 99.99,
        "image": "/static/img/hoodie1.jpg",
        "images": ["/static/img/hoodie1.jpg", "/static/img/hoodie2.jpg"],
        "description": "Удобное худи из плотного трикотажа с мягким начёсом.",
        "sizes": ["S", "M", "L", "XL"],
        "special": False
    },
    {
        "id": 4,
        "name": "Худи Special Edition",
        "price": 109.99,
        "image": "/static/img/hoodie2.jpg",
        "images": ["/static/img/hoodie2.jpg", "/static/img/hoodie1.jpg"],
        "description": "Лимитированная серия с авторским принтом.",
        "sizes": ["S", "M", "L", "XL"],
        "special": True
    },
    {
        "id": 5,
        "name": "Футболка UYO Classic",
        "price": 49.99,
        "image": "/static/img/tshirt1.jpg",
        "images": ["/static/img/tshirt1.jpg", "/static/img/tshirt2.jpg"],
        "description": "Базовая футболка из 100% органического хлопка.",
        "sizes": ["S", "M", "L", "XL"],
        "special": False
    },
    {
        "id": 6,
        "name": "Футболка C4 Special",
        "price": 59.99,
        "image": "/static/img/tshirt2.jpg",
        "images": ["/static/img/tshirt2.jpg", "/static/img/tshirt1.jpg"],
        "description": "Футболка специального дропа с уникальным дизайном.",
        "sizes": ["S", "M", "L", "XL"],
        "special": True
    }
]

# Pydantic-модели для заказа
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

@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info('Сервер UYO запущен')
    yield
    logger.info('Сервер UYO остановлен')

app = FastAPI(
    title='UYO Store API',
    description='Личный мерч-магазин UYO / C4 GET MARKET',
    version='1.0.0',
    lifespan=lifespan,
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=['*'],
    allow_credentials=True,
    allow_methods=['*'],
    allow_headers=['*'],
)

# Middleware логирования
@app.middleware("http")
async def log_requests(request: Request, call_next):
    logger.info(f'{request.method} {request.url}')
    response = await call_next(request)
    return response

# Подключение статики и шаблонов
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
static_dir = os.path.join(BASE_DIR, 'static')
os.makedirs(static_dir, exist_ok=True)
app.mount('/static', StaticFiles(directory=static_dir), name='static')
templates = Jinja2Templates(directory=os.path.join(BASE_DIR, 'templates'))

# ---------- МАРШРУТЫ ----------
@app.get('/', response_class=HTMLResponse)
async def landing(request: Request):
    all_products = SAMPLE_PRODUCTS
    return templates.TemplateResponse('landing.html', {
        'request': request,
        'products': all_products,
        'products_json': json.dumps(all_products, ensure_ascii=False)
    })

@app.get('/catalog', response_class=HTMLResponse)
async def catalog_page(request: Request, filter: str = 'all'):
    if filter == 'special':
        products = [p for p in SAMPLE_PRODUCTS if p['special']]
    else:
        products = SAMPLE_PRODUCTS
    return templates.TemplateResponse('catalog.html', {
        'request': request,
        'products': products,
        'filter': filter,
        'products_json': json.dumps(products, ensure_ascii=False)
    })

@app.get('/product/{product_id}', response_class=HTMLResponse)
async def product_detail(request: Request, product_id: int):
    product = next((p for p in SAMPLE_PRODUCTS if p['id'] == product_id), None)
    if not product:
        return HTMLResponse("Товар не найден", status_code=404)
    return templates.TemplateResponse('product.html', {'request': request, 'product': product})

@app.get('/cart', response_class=HTMLResponse)
async def cart_page(request: Request):
    return templates.TemplateResponse('cart.html', {'request': request, 'items': []})

@app.get('/favorites', response_class=HTMLResponse)
async def favorites_page(request: Request):
    return templates.TemplateResponse('favorites.html', {'request': request, 'items': []})

@app.get('/buyers', response_class=HTMLResponse)
async def buyers_info(request: Request):
    content = """
    <h2>Доставка</h2>
    <p>Доставка осуществляется транспортной компанией СДЭК до пункта выдачи или курьером до двери.</p>
    <ul>
        <li>Срок доставки: от 3 дней в зависимости от региона.</li>
        <li>Стоимость рассчитывается при оформлении заказа.</li>
    </ul>
    <h2>Оплата</h2>
    <p>Доступны следующие способы оплаты:</p>
    <ul>
        <li>Банковской картой (Visa, MasterCard, МИР) через защищённый платёжный шлюз.</li>
        <li>Долями от Т-Банка: делите платёж на несколько частей без переплат.</li>
    </ul>
    <h2>Возврат</h2>
    <p>Возврат возможен в течение 7 дней с момента получения.</p>
    <ul>
        <li>Обратная доставка осуществляется за счёт покупателя.</li>
        <li>Если товар имеет подтверждённый брак, стоимость товара и доставки возвращается на карту в течение 10 рабочих дней (срок зачисления устанавливает банк).</li>
        <li>Если возврат по причине «не подошёл размер»: изделие должно быть в том же состоянии, что и при отправке (сохранены бирки, упаковка). При нарушении товарного вида решение принимается индивидуально, вплоть до отказа в возврате.</li>
    </ul>
    """
    return templates.TemplateResponse('info.html', {'request': request, 'title': 'Покупателям', 'content': content})

@app.get('/contacts', response_class=HTMLResponse)
async def contacts_page(request: Request):
    content = """
    <h2>Наши контакты</h2>
    <p><strong>Адрес шоурума:</strong> г. Владимир, ул. Дворянская, 10</p>
    <p><strong>Телефон:</strong> +7 999 193 99 01 (доб. 4010)</p>
    <p><strong>Почта:</strong> uyoartgallery@gmail.com (ежедневно с 10:00 до 18:00, кроме субботы и воскресенья)</p>
    <p><strong>Telegram поддержки:</strong> @uyosupport_bot (время ответа — от 1 до 2 дней)</p>
    <p><strong>ИП Чумак Никита Ильич</strong></p>
    <p>ИНН 332801123456</p>
    """
    return templates.TemplateResponse('info.html', {'request': request, 'title': 'Контакты', 'content': content})

@app.get('/offer', response_class=HTMLResponse)
async def offer_page(request: Request):
    content = """
    <h2>Публичная оферта</h2>
    <p>Настоящий документ является официальным предложением ИП Чумак Никита Ильич (далее — Продавец) заключить договор купли-продажи товара на изложенных ниже условиях.</p>
    <ol>
        <li><strong>Предмет договора:</strong> Продавец обязуется передать в собственность Покупателя товар, а Покупатель — принять и оплатить его.</li>
        <li><strong>Цена и оплата:</strong> Цена товара указывается на сайте. Оплата производится на условиях, описанных в разделе «Покупателям».</li>
        <li><strong>Доставка:</strong> Осуществляется в соответствии с выбранным способом при оформлении заказа.</li>
        <li><strong>Возврат и обмен:</strong> Регулируется правилами, изложенными в разделе «Покупателям».</li>
        <li><strong>Персональные данные:</strong> Обрабатываются согласно Политике конфиденциальности.</li>
        <li>Настоящая оферта вступает в силу с момента оформления заказа и действует до исполнения обязательств сторонами.</li>
    </ol>
    """
    return templates.TemplateResponse('info.html', {'request': request, 'title': 'Публичная оферта', 'content': content})

@app.get('/privacy', response_class=HTMLResponse)
async def privacy_page(request: Request):
    content = """
    <h2>Политика конфиденциальности магазина UYO (C4 GET MARKET)</h2>
    <p>Мы ценим ваше доверие и ответственно относимся к защите личной информации.</p>
    <h3>1. Какие данные мы собираем?</h3>
    <ul>
        <li>ФИО, контактные данные (email, телефон, Telegram), адрес доставки, ИНН (только для отправок в Казахстан).</li>
        <li>Историю заказов, содержимое корзины, выбранные товары.</li>
    </ul>
    <h3>2. Как мы используем данные?</h3>
    <ul>
        <li>Для оформления и выполнения заказов.</li>
        <li>Для связи с вами по вопросам заказа.</li>
        <li>Для отправки информационных сообщений (рассылка, если вы дали согласие).</li>
    </ul>
    <h3>3. Передача данных третьим лицам</h3>
    <p>Ваши данные не передаются третьим лицам, за исключением случаев, предусмотренных законодательством (налоговые органы) или необходимых для доставки (перевозчику СДЭК).</p>
    <h3>4. Хранение и защита</h3>
    <p>Все данные хранятся на защищённых серверах. Мы применяем организационные и технические меры для предотвращения несанкционированного доступа.</p>
    <h3>5. Ваши права</h3>
    <p>Вы можете запросить уточнение или удаление своих данных, написав на uyoartgallery@gmail.com.</p>
    <p>Настоящая политика действует с 01.06.2026 и может обновляться. Актуальная версия всегда доступна на этой странице.</p>
    """
    return templates.TemplateResponse('info.html', {'request': request, 'title': 'Конфиденциальность', 'content': content})

@app.get('/checkout', response_class=HTMLResponse)
async def checkout_page(request: Request):
    return templates.TemplateResponse('checkout.html', {'request': request})

@app.post('/checkout')
async def process_checkout(order: OrderForm):
    order_number = '#' + str(random.randint(100000000, 999999999))
    logger.info(f'НОВЫЙ ЗАКАЗ {order_number}: {order.json()}')
    logger.info(f'Отправка подтверждения на {order.email} для заказа {order_number}')
    return {"order_number": order_number}