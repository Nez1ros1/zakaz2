import asyncio
import os
import random
import string
import logging
from aiogram import Bot, Dispatcher, F, Router
from aiogram.filters import CommandStart, Command, CommandObject
from aiogram.types import Message, CallbackQuery, FSInputFile, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode

# --- КОНФИГУРАЦИЯ ---
API_TOKEN = '8735719484:AAFgDaKASKFyeNlmPapWB-WnxrQMqPbVMAc'
BOT_USERNAME = "@FunpayRobots_bot"
MANAGER = "@funpay_robots"

# Ссылки
REVIEWS_URL = "https://otzovik.com/reviews/funpay_ru-birzha_igrovih_cennostey/"
RULES_URL = "https://telegra.ph/Pravila-FunPay-03-20"
MORE_INFO_URL = "https://funpay.com/"
PHOTO_PATH = r"C:\Users\ADMIN\Downloads\Без названия.png" 

logging.basicConfig(level=logging.INFO)

bot = Bot(token=API_TOKEN, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
dp = Dispatcher()
router = Router()
dp.include_router(router)

# --- ХРАНИЛИЩА ДАННЫХ ---
DEALS = {}
PAYMENT_ACCESS = set() 
USER_STATS = {}
USER_LANGS = {}  # Хранилище языков пользователей: id -> 'ru' или 'en'

# --- СИСТЕМА ПЕРЕВОДОВ (i18n) ---
TEXTS = {
    'ru': {
        'start_text': "💎 <b>Добро пожаловать в FunPay — сервис безопасных и удобных сделок!</b>\n\nНаши преимущества:\n🔷 Автоматические сделки\n🔷 Вывод в любой валюте\n🔷 Поддержка 24/7\n🔷 Удобный интерфейс\n\n💎 Защита обеих сторон\nВыберите нужный раздел ниже:",
        'btn_create': "📝 Создать сделку",
        'btn_my_deals': "📋 Мои сделки",
        'btn_verif': "🔐 Верификация",
        'btn_reqs': "💳 Реквизиты",
        'btn_lang': "🌐 Язык",
        'btn_reviews': "⭐ Отзывы",
        'btn_rules': "📜 Правила",
        'btn_more': "ℹ️ Подробнее",
        'btn_support': "📞 Поддержка",
        'stats': "📊 <b>Ваша статистика:</b>\n• Всего создано сделок: {total_deals}\n• Успешных сделок: {success_deals}\n• Общий объем: {volume:g}\n• Рейтинг продавца: {rating} ⭐️\n• Рефералов: 0\n• <b>Верификация не пройдена ❌</b>\n• Баланс: 0 ₽\n\n<b>Что дает премиум-статус:</b>\n• Верификация продавца - знак доверия\n• Гарант сделок - защита от мошенников\n• Приоритетная поддержка - быстрые ответы\n\nВсего сделок в сервисе: 12459 \n<i>Статистика обновляется каждые 30 минут</i>",
        'choose_curr': "Выберите валюту сделки:",
        'enter_amt': "Введите сумму сделки:",
        'enter_item': "Введите название товара/услуги:",
        'enter_reqs': "Укажите ваши реквизиты для получения выплаты:",
        'deal_created': "✅ <b>Сделка #{d_id} создана!</b>\n\n📦 Товар: {item}\n💰 Сумма: {amount} {curr}\n\n🔗 Отправьте эту ссылку покупателю:\n{link}",
        'my_deals_empty': "📂 <b>Мои сделки:</b>\nУ вас 0 успешных сделок.",
        'reqs_menu': "💳 <b>Управление реквизитами FunPay</b>\n\nВыберите действие для настройки вывода средств:",
        'btn_change_ton': "💎 Изменить TON",
        'btn_change_rub': "💳 Изменить RUB карту",
        'btn_withdraw': "💸 Вывод средств",
        'btn_back': "⬅️ Назад",
        'withdraw_err': "❌ Минимальная сумма вывода: 1700 руб.",
        'in_dev': "Раздел в разработке",
        'lang_changed': "🇷🇺 Язык изменен на Русский",
        'buyer_deal': "🛡 <b>Безопасная Сделка FunPay #{d_id}</b>\n\n👤 Продавец: {nick}\n📦 Товар: {item}\n💰 К оплате: <b>{amount} {curr}</b>\n\n<i>Гарант удерживает средства до подтверждения выполнения заказа.</i>",
        'btn_pay': "💳 Оплатить",
        'btn_home': "🏠 Меню",
        'wait_pay': "🔄 <b>Ожидание оплаты сделки #{d_id}</b>\n\nПожалуйста, перейдите в безопасную систему для оплаты <b>{amount} {curr}</b>:",
        'go_pay': "💳 Перейти к оплате",
        'pay_sim_success': "🎉 Оплата успешно симулирована! Продавец получил уведомление."
    },
    'en': {
        'start_text': "💎 <b>Welcome to FunPay — safe and convenient trading!</b>\n\nOur advantages:\n🔷 Automated trades\n🔷 Withdrawal in any currency\n🔷 24/7 Support\n🔷 User-friendly interface\n\n💎 Protection for both parties\nSelect a section below:",
        'btn_create': "📝 Create Deal",
        'btn_my_deals': "📋 My Deals",
        'btn_verif': "🔐 Verification",
        'btn_reqs': "💳 Requisites",
        'btn_lang': "🌐 Language",
        'btn_reviews': "⭐ Reviews",
        'btn_rules': "📜 Rules",
        'btn_more': "ℹ️ Details",
        'btn_support': "📞 Support",
        'stats': "📊 <b>Your Statistics:</b>\n• Total deals created: {total_deals}\n• Successful deals: {success_deals}\n• Total volume: {volume:g}\n• Seller rating: {rating} ⭐️\n• Referrals: 0\n• <b>Verification not passed ❌</b>\n• Balance: 0 ₽\n\n<b>Premium status benefits:</b>\n• Seller verification - a sign of trust\n• Deal guarantor - protection against scammers\n• Priority support - fast replies\n\nTotal service deals: 12459 \n<i>Stats are updated every 30 minutes</i>",
        'choose_curr': "Select deal currency:",
        'enter_amt': "Enter deal amount:",
        'enter_item': "Enter product/service name:",
        'enter_reqs': "Enter your payment details for withdrawal:",
        'deal_created': "✅ <b>Deal #{d_id} created!</b>\n\n📦 Item: {item}\n💰 Amount: {amount} {curr}\n\n🔗 Send this link to the buyer:\n{link}",
        'my_deals_empty': "📂 <b>My Deals:</b>\nYou have 0 successful deals.",
        'reqs_menu': "💳 <b>Requisites Management</b>\n\nSelect an action to setup withdrawals:",
        'btn_change_ton': "💎 Change TON",
        'btn_change_rub': "💳 Change RUB Card",
        'btn_withdraw': "💸 Withdraw funds",
        'btn_back': "⬅️ Back",
        'withdraw_err': "❌ Minimum withdrawal amount: 1700 RUB.",
        'in_dev': "Section is under development",
        'lang_changed': "🇬🇧 Language changed to English",
        'buyer_deal': "🛡 <b>FunPay Safe Deal #{d_id}</b>\n\n👤 Seller: {nick}\n📦 Item: {item}\n💰 To pay: <b>{amount} {curr}</b>\n\n<i>The guarantor holds the funds until order completion.</i>",
        'btn_pay': "💳 Pay",
        'btn_home': "🏠 Menu",
        'wait_pay': "🔄 <b>Waiting for payment on deal #{d_id}</b>\n\nPlease proceed to the secure system to pay <b>{amount} {curr}</b>:",
        'go_pay': "💳 Proceed to Payment",
        'pay_sim_success': "🎉 Payment simulated successfully! The seller has been notified."
    }
}

def t(uid, key, **kwargs):
    lang = USER_LANGS.get(uid, 'ru')
    text = TEXTS[lang].get(key, TEXTS['ru'].get(key, key))
    if kwargs:
        return text.format(**kwargs)
    return text

def get_stats(uid):
    if uid not in USER_STATS:
        USER_STATS[uid] = {'total_deals': 0, 'success_deals': 0, 'volume': 0.0, 'rating': 0.0}
    return USER_STATS[uid]

# --- КЛАВИАТУРЫ ---
def get_main_kb(uid):
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text=t(uid, 'btn_create'), callback_data="make_deal")],
        [InlineKeyboardButton(text=t(uid, 'btn_my_deals'), callback_data="my_deals"), 
         InlineKeyboardButton(text=t(uid, 'btn_verif'), callback_data="v_stats")],
        [InlineKeyboardButton(text=t(uid, 'btn_reqs'), callback_data="requisites"), 
         InlineKeyboardButton(text=t(uid, 'btn_lang'), callback_data="lang")],
        [InlineKeyboardButton(text=t(uid, 'btn_reviews'), url=REVIEWS_URL),
         InlineKeyboardButton(text=t(uid, 'btn_rules'), url=RULES_URL)],
        [InlineKeyboardButton(text=t(uid, 'btn_more'), url=MORE_INFO_URL),
         InlineKeyboardButton(text=t(uid, 'btn_support'), url=f"https://t.me/{MANAGER[1:]}")]
    ])

# --- FSM СОСТОЯНИЯ ---
class DealCreate(StatesGroup):
    curr = State()
    amount = State()
    item = State()
    reqs = State()

class EchoState(StatesGroup):
    waiting_for_text = State()

# --- СКРЫТЫЕ КОМАНДЫ (НАКРУТКА) ---
@router.message(Command("aboba"))
async def cmd_aboba(m: Message, state: FSMContext):
    await state.set_state(EchoState.waiting_for_text)
    await m.answer("Напишите текст")

@router.message(EchoState.waiting_for_text)
async def process_aboba(m: Message, state: FSMContext):
    await m.answer(m.text)
    await state.clear()

@router.message(Command("copy"))
async def cmd_copy(m: Message, command: CommandObject):
    if command.args:
        await m.answer(command.args)
    else:
        await m.answer("Укажите текст после команды. Пример: /copy Привет!")

@router.message(Command("deals"))
async def cmd_fake_deals(m: Message, command: CommandObject):
    if command.args and command.args.isdigit():
        get_stats(m.from_user.id)['total_deals'] = int(command.args)
        await m.answer(f"✅ Общее кол-во сделок: <b>{command.args}</b>")

@router.message(Command("ddeals"))
async def cmd_fake_ddeals(m: Message, command: CommandObject):
    if command.args and command.args.isdigit():
        get_stats(m.from_user.id)['success_deals'] = int(command.args)
        await m.answer(f"✅ Успешные сделки: <b>{command.args}</b>")

@router.message(Command("rating"))
async def cmd_fake_rating(m: Message, command: CommandObject):
    if command.args:
        try:
            val = float(command.args.replace(',', '.'))
            get_stats(m.from_user.id)['rating'] = min(val, 5.0)
            await m.answer(f"✅ Рейтинг изменен на: <b>{val}</b> ⭐️")
        except: pass

@router.message(Command("payment"))
async def pay_cmd(m: Message):
    PAYMENT_ACCESS.add(m.from_user.id)
    await m.answer("✅ <b>Платежный доступ активирован.</b>")

# --- СМЕНА ЯЗЫКА ---
@router.callback_query(F.data == "lang")
async def lang_menu(c: CallbackQuery):
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🇷🇺 Русский", callback_data="set_lang_ru"),
         InlineKeyboardButton(text="🇺🇸 English", callback_data="set_lang_en")],
        [InlineKeyboardButton(text=t(c.from_user.id, 'btn_back'), callback_data="home")]
    ])
    await c.message.answer("🌍 Выберите язык / Select language:", reply_markup=kb)
    await c.answer()

@router.callback_query(F.data.startswith("set_lang_"))
async def set_lang_cb(c: CallbackQuery):
    lang_code = c.data.split("_")[2]
    USER_LANGS[c.from_user.id] = lang_code
    await c.answer(t(c.from_user.id, 'lang_changed'), show_alert=True)
    await h(c) # Возвращаем в меню с новым языком

# --- ЛОГИКА ОПЛАТЫ ---
@router.callback_query(F.data.startswith("pay_"))
async def handle_pay(c: CallbackQuery):
    d_id = c.data.split("_")[1]
    deal = DEALS.get(d_id)
    if not deal: return

    uid = c.from_user.id
    if uid not in PAYMENT_ACCESS:
        pay_kb = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text=t(uid, 'go_pay'), url="https://funpay.com/pay")]
        ])
        await c.message.answer(t(uid, 'wait_pay', d_id=d_id, amount=deal['amount'], curr=deal['curr']), reply_markup=pay_kb)
    else:
        seller_id = deal['owner_id']
        st = get_stats(seller_id)
        st['success_deals'] += 1
        if st['rating'] == 0.0: st['rating'] = 5.0
        
        buyer_username = f"@{c.from_user.username}" if c.from_user.username else c.from_user.first_name
        seller_msg = f"{buyer_username} оплатил сделку #{d_id} вам необхожимо передать {deal['item']} менеджеру {MANAGER}."
        try: await bot.send_message(seller_id, seller_msg)
        except: pass

        await c.message.answer(t(uid, 'pay_sim_success'))
    await c.answer()

# --- МЕНЮ РЕКВИЗИТОВ И СДЕЛКИ ---
@router.callback_query(F.data == "requisites")
async def req_menu(c: CallbackQuery):
    uid = c.from_user.id
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text=t(uid, 'btn_change_ton'), callback_data="dummy")],
        [InlineKeyboardButton(text=t(uid, 'btn_change_rub'), callback_data="dummy")],
        [InlineKeyboardButton(text=t(uid, 'btn_withdraw'), callback_data="withdraw")],
        [InlineKeyboardButton(text=t(uid, 'btn_back'), callback_data="home")]
    ])
    await c.message.answer(t(uid, 'reqs_menu'), reply_markup=kb)
    await c.answer()

@router.callback_query(F.data == "my_deals")
async def my_deals_cb(c: CallbackQuery):
    uid = c.from_user.id
    await c.message.answer(t(uid, 'my_deals_empty'), reply_markup=get_main_kb(uid))
    await c.answer()

@router.callback_query(F.data == "withdraw")
async def withdraw_cb(c: CallbackQuery):
    await c.answer(t(c.from_user.id, 'withdraw_err'), show_alert=True)

@router.callback_query(F.data == "dummy")
async def dummy_cb(c: CallbackQuery):
    await c.answer(t(c.from_user.id, 'in_dev'), show_alert=True)

# --- СОЗДАНИЕ СДЕЛКИ ---
@router.callback_query(F.data == "make_deal")
async def start_create(c: CallbackQuery, state: FSMContext):
    await state.set_state(DealCreate.curr)
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="💳 RUB", callback_data="c_RUB"), 
         InlineKeyboardButton(text="💵 USD", callback_data="c_USD")],
        [InlineKeyboardButton(text="⭐️ Stars", callback_data="c_STARS"),
         InlineKeyboardButton(text="💎 TON", callback_data="c_TON")]
    ])
    await c.message.answer(t(c.from_user.id, 'choose_curr'), reply_markup=kb)
    await c.answer()

@router.callback_query(F.data.startswith("c_"))
async def set_cur(c: CallbackQuery, state: FSMContext):
    await state.update_data(curr=c.data.split("_")[1])
    await state.set_state(DealCreate.amount)
    await c.message.answer(t(c.from_user.id, 'enter_amt'))
    await c.answer()

@router.message(DealCreate.amount)
async def set_amt(m: Message, state: FSMContext):
    await state.update_data(amount=m.text)
    await state.set_state(DealCreate.item)
    await m.answer(t(m.from_user.id, 'enter_item'))

@router.message(DealCreate.item)
async def set_itm(m: Message, state: FSMContext):
    await state.update_data(item=m.text)
    await state.set_state(DealCreate.reqs)
    await m.answer(t(m.from_user.id, 'enter_reqs'))

@router.message(DealCreate.reqs)
async def finish(m: Message, state: FSMContext):
    await state.update_data(reqs=m.text)
    data = await state.get_data()
    d_id = ''.join(random.choices(string.ascii_uppercase + string.digits, k=6))
    
    DEALS[d_id] = {
        "owner_id": m.from_user.id,
        "owner_nick": m.from_user.username or m.from_user.first_name,
        **data
    }
    
    get_stats(m.from_user.id)['total_deals'] += 1
    bot_info = await bot.get_me()
    link = f"https://t.me/{bot_info.username}?start=deal_{d_id}"
    
    msg_text = t(m.from_user.id, 'deal_created', d_id=d_id, item=data['item'], amount=data['amount'], curr=data['curr'], link=link)
    
    await m.answer(msg_text, reply_markup=get_main_kb(m.from_user.id))
    await state.clear()

# --- СТАРТ ---
@router.message(CommandStart())
async def start(m: Message, state: FSMContext = None, command: CommandObject = None):
    if state: await state.clear()
    uid = m.from_user.id
    
    if command and command.args and command.args.startswith("deal_"):
        d_id = command.args.split("_")[1]
        if d_id in DEALS:
            d = DEALS[d_id]
            deal_text = t(uid, 'buyer_deal', d_id=d_id, nick=f"@{d['owner_nick']}", item=d['item'], amount=d['amount'], curr=d['curr'])
            kb = InlineKeyboardMarkup(inline_keyboard=[
                [InlineKeyboardButton(text=t(uid, 'btn_pay'), callback_data=f"pay_{d_id}")],
                [InlineKeyboardButton(text=t(uid, 'btn_home'), callback_data="home")]
            ])
            await m.answer(deal_text, reply_markup=kb)
            return

    if os.path.exists(PHOTO_PATH):
        # Если m.answer_photo не принимает reply_markup, то отправляем с caption
        await m.answer_photo(photo=FSInputFile(PHOTO_PATH), caption=t(uid, 'start_text'), reply_markup=get_main_kb(uid))
    else:
        await m.answer(t(uid, 'start_text'), reply_markup=get_main_kb(uid))

@router.callback_query(F.data == "v_stats")
async def v_stats(c: CallbackQuery):
    uid = c.from_user.id
    st = get_stats(uid)
    await c.message.answer(t(uid, 'stats', **st), reply_markup=get_main_kb(uid))
    await c.answer()

@router.callback_query(F.data == "home")
async def h(c: CallbackQuery):
    await start(c.message)
    await c.answer()

async def main():
    await bot.delete_webhook(drop_pending_updates=True)
    await dp.start_polling(bot)

if __name__ == '__main__':
    asyncio.run(main())
