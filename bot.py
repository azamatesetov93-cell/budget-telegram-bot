import asyncio
import requests
from aiogram import Bot, Dispatcher, types
from aiogram.types import ReplyKeyboardMarkup, KeyboardButton
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.filters import CommandStart

# ====== НАСТРОЙКИ ======
BOT_TOKEN = "8252987347:AAFYofYRXFCtrGrxK_FNajiS-uuGp2Oytfg"
WEB_APP_URL = "https://script.google.com/macros/s/AKfycbzzanfxHmpLO_1OHkQD067Qolb19CyaSzDfAZNq8rvTU67okKjMMzI9HFZtI6w43ovw/exec"

CATEGORIES = [
    "Продукты",
    "Жиындарға",
    "Шопинг",
    "Берілген қарыздар",
    "Машинаға",
    "Депозит",
    "Благотворительность"
]

# ======================

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()

# ====== СОСТОЯНИЯ ======
class ExpenseState(StatesGroup):
    amount = State()
    category = State()
    comment = State()

class IncomeState(StatesGroup):
    amount = State()
    comment = State()

# ====== КЛАВИАТУРЫ ======
main_kb = ReplyKeyboardMarkup(
    keyboard=[
        [KeyboardButton(text="➕ Расход"), KeyboardButton(text="💰 Пополнить баланс")],
        [KeyboardButton(text="📊 Баланс")]
    ],
    resize_keyboard=True
)

def category_kb():
    return ReplyKeyboardMarkup(
        keyboard=[[KeyboardButton(text=c)] for c in CATEGORIES],
        resize_keyboard=True
    )

# ====== START ======
@dp.message(CommandStart())
async def start(message: types.Message):
    await message.answer(
        "Привет! Это общий бюджет.\nВыберите действие:",
        reply_markup=main_kb
    )

# ====== РАСХОД ======
@dp.message(lambda m: m.text == "➕ Расход")
async def add_expense_start(message: types.Message, state: FSMContext):
    await state.set_state(ExpenseState.amount)
    await message.answer("Введите сумму расхода:")

@dp.message(ExpenseState.amount)
async def add_expense_amount(message: types.Message, state: FSMContext):
    if not message.text.isdigit():
        await message.answer("Введите число.")
        return
    await state.update_data(amount=int(message.text))
    await state.set_state(ExpenseState.category)
    await message.answer("Выберите категорию:", reply_markup=category_kb())

@dp.message(ExpenseState.category)
async def add_expense_category(message: types.Message, state: FSMContext):
    await state.update_data(category=message.text)
    await state.set_state(ExpenseState.comment)
    await message.answer("Комментарий (или напишите - ): ")

@dp.message(ExpenseState.comment)
async def add_expense_comment(message: types.Message, state: FSMContext):
    data = await state.get_data()
    comment = "" if message.text == "-" else message.text

    payload = {
        "action": "addExpense",
        "who": message.from_user.full_name,
        "category": data["category"],
        "amount": data["amount"],
        "comment": comment
    }
    requests.post(WEB_APP_URL, json=payload)

    balance = requests.post(WEB_APP_URL, json={"action": "getBalance"}).json()["balance"]

    text = f"✅ Расход добавлен\n–{data['amount']} ₸\nБаланс: {balance} ₸"
    if balance < 0:
        text = "⚠️ Баланс отрицательный\n\n" + text

    await message.answer(text, reply_markup=main_kb)
    await state.clear()

# ====== ДОХОД ======
@dp.message(lambda m: m.text == "💰 Пополнить баланс")
async def add_income_start(message: types.Message, state: FSMContext):
    await state.set_state(IncomeState.amount)
    await message.answer("Введите сумму пополнения:")

@dp.message(IncomeState.amount)
async def add_income_amount(message: types.Message, state: FSMContext):
    if not message.text.isdigit():
        await message.answer("Введите число.")
        return
    await state.update_data(amount=int(message.text))
    await state.set_state(IncomeState.comment)
    await message.answer("Комментарий (или напишите - ): ")

@dp.message(IncomeState.comment)
async def add_income_comment(message: types.Message, state: FSMContext):
    data = await state.get_data()
    comment = "" if message.text == "-" else message.text

    payload = {
        "action": "addIncome",
        "who": message.from_user.full_name,
        "amount": data["amount"],
        "comment": comment
    }
    requests.post(WEB_APP_URL, json=payload)

    balance = requests.post(WEB_APP_URL, json={"action": "getBalance"}).json()["balance"]

    await message.answer(
        f"💰 Баланс пополнен\n+{data['amount']} ₸\nБаланс: {balance} ₸",
        reply_markup=main_kb
    )
    await state.clear()

# ====== БАЛАНС ======
@dp.message(lambda m: m.text == "📊 Баланс")
async def show_balance(message: types.Message):
    balance = requests.post(WEB_APP_URL, json={"action": "getBalance"}).json()["balance"]
    await message.answer(f"💳 Текущий баланс: {balance} ₸", reply_markup=main_kb)

# ====== ЗАПУСК ======
async def main():
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
