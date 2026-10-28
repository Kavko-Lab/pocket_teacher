from aiogram import Router
from aiogram.types import Message
from aiogram.filters import CommandStart


router = Router()

@router.message(CommandStart())
async def smd_start(message: Message):
    """Handler for the /start command"""
    user_telegram_id = message.from_user.id
    username = message.from_user.username or message.from_user.first_name


    await message.answer(
        f"Привет, {username}!🎓\n"
        f"Я твой AI-наставник и помощник в изучении новых знаний. \n"
        f"Я могу помочь тебе организовать и структурировать информацию, которую ты хочешь изучить. \n"
        f"А также проводить квизы для проверки знаний."
    )
