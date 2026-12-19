import asyncio
import aiosqlite

from aiogram import Bot, Dispatcher, F
from aiogram.types import (
    Message, CallbackQuery,
    InlineKeyboardMarkup, InlineKeyboardButton,
    ReplyKeyboardMarkup, KeyboardButton,
    ReplyKeyboardRemove
)
from aiogram.filters import CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.storage.memory import MemoryStorage


BOT_TOKEN = "9151729429:AAEnedIiHTLa3vgQPFMTssBEWYdpxii4OUY"
ADMIN_ID = 5933640149
DB_PATH = "shop.db"

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher(storage=MemoryStorage())

CATEGORIES = {
    "feed": {"uy": "🌾 يەم تۈرى", "ar": "🌾 أنواع العلف"},
    "birds": {"uy": "🐦 شاتۇت قۇشلار", "ar": "🐦 طيور الشاتوت"},
    "poultry": {"uy": "🍗 سويۇلغان توخۇ ۋە كەپتەرلەر", "ar": "🍗 دجاج وحمام مذبوح"}
}

TEXTS = {
    "uy": {
        "welcome": "خۇش كەلدىڭىز! تۆۋەندىن كاتېگورىيە تاللاڭ:",
        "admin_panel": "⚙️ باشقۇرۇش كۆزنىكى",
        "add_product": "➕ مال قوشۇش",
        "delete_product": "🗑️ مال ئۆچۈرۈش",
        "buy": "🛒 سېتىۋېلىش",
        "send_photo": "مالنىڭ رەسىمىنى يوللاڭ:",
        "send_price": "مالنىڭ باھاسىنى يېزىڭ:",
        "send_desc_uy": "ئۇيغۇرچە چۈشەندۈرۈش يېزىڭ:",
        "send_desc_ar": "ئەرەبچە چۈشەندۈرۈش يېزىڭ:",
        "added": "✅ مال قوشۇلدى!",
        "deleted": "✅ مال ئۆچۈرۈلدى!",
        "no_products": "ھازىرچە مال يوق.",
        "order_sent": "✅ زاكازىڭىز قوبۇل قىلىندى!",
        "lang_changed": "تىل ئۆزگەرتىلدى.",
        "back": "⬅️ قايتىش",
        "send_phone": "📱 تېلېفون نومۇرىڭىزنى يوللاڭ:",
        "phone_button": "📱 تېلېفون نومۇرۇمنى يوللاش",
        "orders": "📋 زاكازلار",
        "sent": "✅ ئۇچۇرىڭىز يوللاندى."
    },
    "ar": {
        "welcome": "مرحباً! اختر الفئة:",
        "admin_panel": "⚙️ لوحة الإدارة",
        "add_product": "➕ إضافة منتج",
        "delete_product": "🗑️ حذف منتج",
        "buy": "🛒 شراء",
        "send_photo": "أرسل صورة المنتج:",
        "send_price": "أدخل السعر:",
        "send_desc_uy": "الوصف بالأوغورية:",
        "send_desc_ar": "الوصف بالعربية:",
        "added": "✅ تمت الإضافة!",
        "deleted": "✅ تم الحذف!",
        "no_products": "لا توجد منتجات.",
        "order_sent": "✅ تم استلام طلبك!",
        "lang_changed": "تم تغيير اللغة.",
        "back": "⬅️ رجوع",
        "send_phone": "📱 أرسل رقم هاتفك:",
        "phone_button": "📱 مشاركة رقم الهاتف",
        "orders": "📋 الطلبات",
        "sent": "✅ تم إرسال رسالتك."
    }
}

def t(key, lang):
    return TEXTS.get(lang, TEXTS["uy"]).get(key, key)

async def init_db():
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("""
        CREATE TABLE IF NOT EXISTS products (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            category TEXT NOT NULL,
            photo_id TEXT,
            price TEXT,
            description_uy TEXT,
            description_ar TEXT
        )
        """)
        await db.execute("""
        CREATE TABLE IF NOT EXISTS users (
            user_id INTEGER PRIMARY KEY,
            language TEXT DEFAULT 'uy'
        )
        """)
        await db.execute("""
        CREATE TABLE IF NOT EXISTS orders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            username TEXT,
            phone TEXT,
            product_id INTEGER,
            product_name TEXT,
            price TEXT,
            status TEXT DEFAULT 'يېڭى',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
        """)
        await db.commit()

async def add_product(category, photo_id, price, desc_uy, desc_ar):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("""
        INSERT INTO products
        (category, photo_id, price, description_uy, description_ar)
        VALUES (?, ?, ?, ?, ?)
        """, (category, photo_id, price, desc_uy, desc_ar))
        await db.commit()

async def get_products(category):
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cursor = await db.execute(
            "SELECT * FROM products WHERE category=? ORDER BY id DESC",
            (category,)
        )
        return await cursor.fetchall()

async def get_product_by_id(pid):
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cursor = await db.execute(
            "SELECT * FROM products WHERE id=?",
            (pid,)
        )
        return await cursor.fetchone()

async def delete_product(pid):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("DELETE FROM products WHERE id=?", (pid,))
        await db.commit()

async def get_user_lang(user_id):
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute(
            "SELECT language FROM users WHERE user_id=?",
            (user_id,)
        )
        row = await cursor.fetchone()
        return row[0] if row else "uy"

async def set_user_lang(user_id, lang):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("""
        INSERT OR REPLACE INTO users (user_id, language)
        VALUES (?, ?)
        """, (user_id, lang))
        await db.commit()

async def save_order(user_id, username, phone, pid, name, price):
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute("""
        INSERT INTO orders
        (user_id, username, phone, product_id, product_name, price)
        VALUES (?, ?, ?, ?, ?, ?)
        """, (user_id, username, phone, pid, name, price))
        await db.commit()
        return cursor.lastrowid

async def get_orders():
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cursor = await db.execute(
            "SELECT * FROM orders ORDER BY id DESC LIMIT 30"
        )
        return await cursor.fetchall()

class AddProduct(StatesGroup):
    photo = State()
    price = State()
    desc_uy = State()
    desc_ar = State()

class OrderState(StatesGroup):
    phone = State()

class Messaging(StatesGroup):
    to_admin = State()

def main_kb(lang, is_admin=False):
    kb = [
        [InlineKeyboardButton(
            text=CATEGORIES[k][lang],
            callback_data=f"cat_{k}"
        )]
        for k in CATEGORIES
    ]
    if is_admin:
        kb.append([InlineKeyboardButton(
            text=t("admin_panel", lang),
            callback_data="admin"
        )])
    kb.append([InlineKeyboardButton(
        text="🌐 ئۇيغۇرچە / العربية",
        callback_data="lang"
    )])
    return InlineKeyboardMarkup(inline_keyboard=kb)

def phone_kb(lang):
    return ReplyKeyboardMarkup(
        keyboard=[[
            KeyboardButton(
                text=t("phone_button", lang),
                request_contact=True
            )
        ]],
        resize_keyboard=True,
        one_time_keyboard=True
    )

def admin_kb(lang):
    kb = [
        [InlineKeyboardButton(
            text=CATEGORIES[k][lang],
            callback_data=f"ac_{k}"
        )]
        for k in CATEGORIES
    ]
    kb.append([InlineKeyboardButton(
        text=t("orders", lang),
        callback_data="orders"
    )])
    kb.append([InlineKeyboardButton(
        text=t("back", lang),
        callback_data="back"
    )])
    return InlineKeyboardMarkup(inline_keyboard=kb)

@dp.message(CommandStart())
async def start(msg: Message):
    lang = await get_user_lang(msg.from_user.id)
    await set_user_lang(msg.from_user.id, lang)
    await msg.answer(
        t("welcome", lang),
        reply_markup=main_kb(lang, msg.from_user.id == ADMIN_ID)
    )

@dp.callback_query(F.data == "lang")
async def switch_lang(call: CallbackQuery):
    current = await get_user_lang(call.from_user.id)
    new = "ar" if current == "uy" else "uy"
    await set_user_lang(call.from_user.id, new)
    await call.message.edit_text(
        t("welcome", new),
        reply_markup=main_kb(new, call.from_user.id == ADMIN_ID)
    )
    await call.answer(t("lang_changed", new))

@dp.callback_query(F.data.startswith("cat_"))
async def show_cat(call: CallbackQuery):
    cat = call.data[4:]
    if cat not in CATEGORIES:
        await call.answer("Invalid category")
        return
    lang = await get_user_lang(call.from_user.id)
    products = await get_products(cat)
    if not products:
        await call.answer(t("no_products", lang), show_alert=True)
        return
    for p in products:
        description = p["description_uy"] if lang == "uy" else p["description_ar"]
        caption = f"{description}\n\n💰 {p['price']}"
        kb = InlineKeyboardMarkup(inline_keyboard=[[
            InlineKeyboardButton(
                text=t("buy", lang),
                callback_data=f"buy_{p['id']}"
            )
        ]])
        if p["photo_id"]:
            await call.message.answer_photo(p["photo_id"], caption=caption, reply_markup=kb)
        else:
            await call.message.answer(caption, reply_markup=kb)
    await call.answer()

@dp.callback_query(F.data.startswith("buy_"))
async def buy(call: CallbackQuery, state: FSMContext):
    try:
        pid = int(call.data[4:])
    except ValueError:
        await call.answer("Invalid ID")
        return
    p = await get_product_by_id(pid)
    if not p:
        await call.answer("مال تېپىلمىدى")
        return
    lang = await get_user_lang(call.from_user.id)
    await state.clear()
    await state.update_data(
        product_id=pid,
        category=p["category"],
        price=p["price"],
        photo_id=p["photo_id"]
    )
    await call.message.answer(t("send_phone", lang), reply_markup=phone_kb(lang))
    await state.set_state(OrderState.phone)
    await call.answer()

@dp.message(OrderState.phone)
async def receive_phone(msg: Message, state: FSMContext):
    if msg.contact:
        if msg.contact.user_id != msg.from_user.id:
            await msg.answer("ئۆز نومۇرىڭىزنى يوللاڭ.")
            return
        phone = msg.contact.phone_number
    elif msg.text:
        phone = msg.text.strip()
        if len(phone) < 7 or len(phone) > 20:
            await msg.answer("تېلېفون نومۇرىنى توغرا يېزىڭ.")
            return
    else:
        await msg.answer("تېلېفون نومۇرىنى يوللاڭ.")
        return
    data = await state.get_data()
    product_name = CATEGORIES[data["category"]]["uy"]
    username = msg.from_user.username or "يوق"
    order_id = await save_order(
        msg.from_user.id, username, phone,
        data["product_id"], product_name, data["price"]
    )
    admin_text = (
        f"🛒 يېڭى زاكاز #{order_id}\n\n"
        f"📦 مال: {product_name}\n"
        f"💰 باھا: {data['price']}\n"
        f"📱 تېلېفون: {phone}\n"
        f"👤 خېرىدار: @{username}\n"
        f"🆔 ID: {msg.from_user.id}\n"
        f"📌 ھالەت: يېڭى"
    )
    if data.get("photo_id"):
        await bot.send_photo(ADMIN_ID, data["photo_id"], caption=admin_text)
    else:
        await bot.send_message(ADMIN_ID, admin_text)
    lang = await get_user_lang(msg.from_user.id)
    await msg.answer(t("order_sent", lang), reply_markup=ReplyKeyboardRemove())
    await state.set_state(Messaging.to_admin)

@dp.message(Messaging.to_admin)
async def relay(msg: Message):
    if msg.from_user.id == ADMIN_ID:
        return
    prefix = (
        f"📩 خېرىداردىن:\n"
        f"👤 @{msg.from_user.username or 'يوق'}\n"
        f"🆔 {msg.from_user.id}\n\n"
    )
    if msg.text:
        await bot.send_message(ADMIN_ID, prefix + msg.text)
    elif msg.photo:
        await bot.send_photo(ADMIN_ID, msg.photo[-1].file_id, caption=prefix)
    elif msg.document:
        await bot.send_document(ADMIN_ID, msg.document.file_id, caption=prefix)
    else:
        await msg.answer("بۇ خىل ئۇچۇرنى يوللاشقا بولمايدۇ.")
        return
    lang = await get_user_lang(msg.from_user.id)
    await msg.answer(t("sent", lang))

@dp.callback_query(F.data == "admin")
async def admin(call: CallbackQuery):
    if call.from_user.id != ADMIN_ID:
        await call.answer("رۇخسەت يوق", show_alert=True)
        return
    lang = await get_user_lang(call.from_user.id)
    await call.message.edit_text(t("admin_panel", lang), reply_markup=admin_kb(lang))
    await call.answer()

@dp.callback_query(F.data.startswith("ac_"))
async def admin_cat(call: CallbackQuery):
    if call.from_user.id != ADMIN_ID:
        return
    cat = call.data[3:]
    if cat not in CATEGORIES:
        await call.answer("Invalid category")
        return
    lang = await get_user_lang(call.from_user.id)
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text=t("add_product", lang), callback_data=f"add_{cat}")],
        [InlineKeyboardButton(text=t("delete_product", lang), callback_data=f"del_{cat}")],
        [InlineKeyboardButton(text=t("back", lang), callback_data="admin")],
    ])
    await call.message.edit_text(CATEGORIES[cat][lang], reply_markup=kb)
    await call.answer()

@dp.callback_query(F.data.startswith("add_"))
async def start_add(call: CallbackQuery, state: FSMContext):
    if call.from_user.id != ADMIN_ID:
        return
    cat = call.data[4:]
    if cat not in CATEGORIES:
        await call.answer("Invalid category")
        return
    await state.clear()
    await state.update_data(category=cat)
    lang = await get_user_lang(call.from_user.id)
    await call.message.answer(t("send_photo", lang))
    await state.set_state(AddProduct.photo)
    await call.answer()

@dp.message(AddProduct.photo)
async def add_photo(msg: Message, state: FSMContext):
    if not msg.photo:
        await msg.answer("رەسىم يوللاڭ.")
        return
    await state.update_data(photo_id=msg.photo[-1].file_id)
    lang = await get_user_lang(msg.from_user.id)
    await msg.answer(t("send_price", lang))
    await state.set_state(AddProduct.price)

@dp.message(AddProduct.price)
async def add_price(msg: Message, state: FSMContext):
    if not msg.text:
        await msg.answer("باھانى يېزىڭ.")
        return
    await state.update_data(price=msg.text.strip())
    lang = await get_user_lang(msg.from_user.id)
    await msg.answer(t("send_desc_uy", lang))
    await state.set_state(AddProduct.desc_uy)

@dp.message(AddProduct.desc_uy)
async def add_desc_uy(msg: Message, state: FSMContext):
    if not msg.text:
        await msg.answer("ئۇيغۇرچە چۈشەندۈرۈش يېزىڭ.")
        return
    await state.update_data(desc_uy=msg.text)
    lang = await get_user_lang(msg.from_user.id)
    await msg.answer(t("send_desc_ar", lang))
    await state.set_state(AddProduct.desc_ar)

@dp.message(AddProduct.desc_ar)
async def add_finish(msg: Message, state: FSMContext):
    if not msg.text:
        await msg.answer("ئەرەبچە چۈشەندۈرۈش يېزىڭ.")
        return
    data = await state.get_data()
    await add_product(
        data["category"], data.get("photo_id"),
        data["price"], data["desc_uy"], msg.text
    )
    lang = await get_user_lang(msg.from_user.id)
    await msg.answer(t("added", lang))
    await state.clear()

@dp.callback_query(F.data.startswith("del_"))
async def del_menu(call: CallbackQuery):
    if call.from_user.id != ADMIN_ID:
        return
    cat = call.data[4:]
    if cat not in CATEGORIES:
        await call.answer("Invalid category")
        return
    products = await get_products(cat)
    lang = await get_user_lang(call.from_user.id)
    if not products:
        await call.answer(t("no_products", lang), show_alert=True)
        return
    for p in products:
        caption = f"{p['description_uy']}\n💰 {p['price']}"
        kb = InlineKeyboardMarkup(inline_keyboard=[[
            InlineKeyboardButton(text="🗑️ ئۆچۈرۈش", callback_data=f"rm_{p['id']}")
        ]])
        if p["photo_id"]:
            await call.message.answer_photo(p["photo_id"], caption=caption, reply_markup=kb)
        else:
            await call.message.answer(caption, reply_markup=kb)
    await call.answer()

@dp.callback_query(F.data.startswith("rm_"))
async def do_rm(call: CallbackQuery):
    if call.from_user.id != ADMIN_ID:
        return
    try:
        pid = int(call.data[3:])
    except ValueError:
        await call.answer("Invalid ID")
        return
    await delete_product(pid)
    lang = await get_user_lang(call.from_user.id)
    await call.message.answer(t("deleted", lang))
    await call.answer()

@dp.callback_query(F.data == "orders")
async def show_orders(call: CallbackQuery):
    if call.from_user.id != ADMIN_ID:
        await call.answer("رۇخسەت يوق", show_alert=True)
        return
    orders = await get_orders()
    if not orders:
        await call.answer("ھازىرچە زاكاز يوق.", show_alert=True)
        return
    for order in orders:
        text = (
            f"📋 زاكاز #{order['id']}\n\n"
            f"📦 مال: {order['product_name']}\n"
            f"💰 باھا: {order['price']}\n"
            f"📱 نومۇر: {order['phone']}\n"
            f"👤 خېرىدار: @{order['username'] or 'يوق'}\n"
            f"🆔 ID: {order['user_id']}\n"
            f"📌 ھالەت: {order['status']}\n"
            f"🕒 ۋاقىت: {order['created_at']}"
        )
        await call.message.answer(text)
    await call.answer()

@dp.callback_query(F.data == "back")
async def back(call: CallbackQuery):
    lang = await get_user_lang(call.from_user.id)
    await call.message.edit_text(
        t("welcome", lang),
        reply_markup=main_kb(lang, call.from_user.id == ADMIN_ID)
    )
    await call.answer()

async def main():
    await init_db()
    print("بوت قوزغىتىلدى...")
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())