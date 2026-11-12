from aiogram import Router
from aiogram.types import Message
from aiogram.filters import Command, CommandStart
from aiogram.fsm.context import FSMContext

from src.database.connection import SessionLocal
from src.database.models import User, KnowledgeItem

from src.bot.states import AddKnowledgeStates

from src.services.llm import ask_ai_mentor


router = Router()

# 1. Commnd /start
@router.message(CommandStart())
async def smd_start(message: Message):
    """Handler for the /start command"""
    telegram_id = message.from_user.id
    username = message.from_user.username or message.from_user.first_name

    # Open a new session for database operations
    db = SessionLocal()
    try:
        user = db.query(User).filter(User.telegram_id == telegram_id).first()

        if not user:
            # Create a new user if not found
            user = User(telegram_id=telegram_id, username=username)
            db.add(user)
            db.commit()
            db.refresh(user)
            registration_status = "Ты успешно зарегистрирован в базе данных! 🎉"
        else:
            registration_status = "Рад снова видеть тебя! Ты уже есть в моей базе. 📚"

    except Exception as e:
        db.rollback()
        registration_status = "Произошла ошибка при регистрации в базе данных."
        print(f"DB Error: {e}")
    finally:
        db.close()

    await message.answer(
        f"Привет, {username}!🎓\n"
        f"Я твой AI-наставник и помощник в изучении новых знаний. \n"
        f"Я могу помочь тебе организовать и структурировать информацию, которую ты хочешь изучить. \n"
        f"А также проводить квизы для проверки знаний. \n"
        f"Введи комманду /add чтобы добавить новую тему для изучения ..."
    )


# 2. Command /add - 
@router.message(Command("add")) 
async def cmd_add(message: Message, state: FSMContext):
    """Handler for the /add command"""
    await message.answer("📚 Давай добавим новый конспект.\n\nВведи **заголовок** для твоего материала:")
    await state.set_state(AddKnowledgeStates.waiting_for_title)


# 3. We receive the headers  
@router.message(AddKnowledgeStates.waiting_for_title)
async def process_title(message: Message, state: FSMContext):
    """Handler we receive heders and proceed to wait for the text"""
    await state.update_data(title=message.text)
    await message.answer("Отлично! Теперь отправь **текст** конспекта или статьи:")
    await state.set_state(AddKnowledgeStates.waiting_for_content)


# 4. We receive the content
@router.message(AddKnowledgeStates.waiting_for_content)
async def process_content(message: Message, state: FSMContext):
    """We receive the content and save bd"""
    content = message.text
    user_data = await state.get_data()
    title = user_data.get("title")

    telegram_id = message.from_user.id

    db = SessionLocal()
    try:
        user = db.query(User).filter(User.telegram_id == telegram_id).first()
        print(f"{user.telegram_id = } +++ {telegram_id = } !!!!!!!!!!!!!!!!!!!!")
        if user:
            item = KnowledgeItem(
                user_id=user.id_user,
                title=title,
                content=content
            )
            db.add(item)
            db.commit()
            await message.answer(f"✅ Конспект **«{title}»** успешно сохранен в базе данных!")
        else:
            await message.answer("❌ Ошибка: пользователь не найден в базе. Попробуй отправить /start.")
    except Exception as e:
        db.rollback()
        await message.answer("⚠️ Произошла ошибка при сохранении конспекта в базу.")
        print(f"DB Error: {e}")
    finally:
        db.close()
        await state.clear()

# 5. Command /list
@router.message(Command("list"))
async def cmd_list(message: Message):
    """display a list of the titles of saved notes"""
    telegram_id = message.from_user.id

    db = SessionLocal()
    try:
        user = db.query(User).filter(User.telegram_id == telegram_id).first()

        if not user or not user.knowledge_items:
            await message.answer("📭 У тебя пока нет сохраненных конспектов. Используй /add, чтобы добавить первый!")
            return

        response_text = "📚 **Твои сохраненные конспекты:**\n\n"
        for idx, item in enumerate(user.knowledge_items, 1):
            response_text += f"{idx}. **{item.title}**\n"

        await message.answer(response_text)

    except Exception as e:
        print(f"Chat Error: {e}")
        await message.answer("⚠️ Произошла ошибка при обработке твоего сообщения.")


# 6. Умный чат с AI-наставником (ловит все текстовые сообщения вне состояний)
@router.message()
async def smart_chat_handler(message: Message, state: FSMContext):
    """Обработчик обычных сообщений для общения с AI-наставником на базе конспектов"""
    telegram_id = message.from_user.id
    user_question = message.text

    db = SessionLocal()
    try:
        # Находим пользователя и подтягиваем его конспекты
        user = db.query(User).filter(User.telegram_id == telegram_id).first()
        
        context_notes = []
        if user and user.knowledge_items:
            # Собираем текст всех конспектов пользователя
            context_notes = [f"Заголовок: {item.title}\nСодержание: {item.content}" for item in user.knowledge_items]

        # Отправляем запрос в LLM
        await message.bot.send_chat_action(chat_id=message.chat.id, action="typing") # Показываем статус «печатает...»
        ai_response = await ask_ai_mentor(user_question, context_notes)

        await message.answer(ai_response)

    except Exception as e:
        print(f"Chat Error: {e}")
        await message.answer("⚠️ Произошла ошибка при обработке твоего сообщения.")
    finally:
        db.close()

