from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.filters import Command, CommandStart
from aiogram.fsm.context import FSMContext

from src.database.connection import SessionLocal
from src.database.models import User, KnowledgeItem

from src.bot.states import AddKnowledgeStates, EditKnowledgeStates

from src.bot.keybords import (
    get_main_menu,
    get_cancel_keyboard,
    get_note_actions_kb,
    get_confirm_delete_kb
)

from src.services.llm import ask_ai_mentor


router = Router()

def _get_user_by_tg_id(db, telegram_id: int) -> User | None:
    """Helper function to get a user by their Telegram ID"""
    return db.query(User).filter(User.telegram_id == telegram_id).first()
    

# 1. Commnd /start
@router.message(CommandStart())
async def smd_start(message: Message):
    """Handler for the /start command"""
    telegram_id = message.from_user.id
    username = message.from_user.username or message.from_user.first_name

    # Open a new session for database operations
    db = SessionLocal()
    try:
        user = _get_user_by_tg_id(db, telegram_id)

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
        print(f"DB Error on /start: {e}")
    finally:
        db.close()

    await message.answer(
        f"Привет, <b>{username}</b>! 🎓\n\n"
        "Я твой AI-наставник. Помогаю структурировать конспекты, "
        "отвечаю на вопросы на основе твоих материалов и готовлю к проверке знаний.\n\n"
        "Воспользуйся кнопками меню ниже или просто напиши вопрос в чат.",
        reply_markup=get_main_menu(),
    )


# --- Помощь и отмена ---
@router.message(Command("help"))
@router.message(F.text == "ℹ️ Помощь")
async def cmd_help(message: Message):
    await message.answer(
        "<b>Как пользоваться ботом:</b>\n"
        "• <b>➕ Добавить конспект</b> (или /add) — сохранить новую тему и текст.\n"
        "• <b>📚 Мои конспекты</b> (или /list) — открыть список конспектов с кнопками чтения, коррекции и удаления.\n"
        "• <b>Любой вопрос в чат</b> — ответ с опорой на твои сохранённые конспекты.\n"
        "• <b>❌ Отмена</b> — прервать текущий шаг ввода.",
        reply_markup=get_main_menu(),
    )


@router.message(F.text == "❌ Отмена")
async def cancel_action(message: Message, state: FSMContext):
    current_state = await state.get_state()
    if current_state is None:
        await message.answer("Нет активного действия для отмены.", reply_markup=get_main_menu())
        return
    await state.clear()
    await message.answer("Действие отменено.", reply_markup=get_main_menu())


# --- 2. Добавление конспекта (/add и кнопка меню) ---
@router.message(Command("add"))
@router.message(F.text == "➕ Добавить конспект")
async def cmd_add(message: Message, state: FSMContext):
    await message.answer(
        "📚 Давай добавим новый конспект.\n\nВведи <b>заголовок</b> для материала:",
        reply_markup=get_cancel_keyboard(),
    )
    await state.set_state(AddKnowledgeStates.waiting_for_title)


@router.message(AddKnowledgeStates.waiting_for_title)
async def process_title(message: Message, state: FSMContext):
    await state.update_data(title=message.text.strip())
    await message.answer(
        "Отлично! Теперь отправь <b>текст</b> конспекта:",
        reply_markup=get_cancel_keyboard(),
    )
    await state.set_state(AddKnowledgeStates.waiting_for_content)


@router.message(AddKnowledgeStates.waiting_for_content)
async def process_content(message: Message, state: FSMContext):
    content = message.text.strip()
    user_data = await state.get_data()
    title = user_data.get("title")
    telegram_id = message.from_user.id

    db = SessionLocal()
    try:
        user = _get_user_by_tg_id(db, telegram_id)
        if not user:
            user = User(telegram_id=telegram_id, username=message.from_user.username or message.from_user.first_name)
            db.add(user)
            db.commit()
            db.refresh(user)

        item = KnowledgeItem(
            user_id=user.id_user,
            title=title,
            content=content,
        )
        db.add(item)
        db.commit()
        await message.answer(
            f"✅ Конспект <b>«{title}»</b> сохранён!",
            reply_markup=get_main_menu(),
        )
    except Exception as e:
        db.rollback()
        print(f"DB Error on add: {e}")
        await message.answer("⚠️ Ошибка при сохранении конспекта.", reply_markup=get_main_menu())
    finally:
        db.close()
        await state.clear()


# --- 3. Список конспектов (/list и кнопка меню) ---
@router.message(Command("list"))
@router.message(F.text == "📚 Мои конспекты")
async def cmd_list(message: Message):
    telegram_id = message.from_user.id

    db = SessionLocal()
    try:
        user = _get_user_by_tg_id(db, telegram_id)
        if not user or not user.knowledge_items:
            await message.answer(
                "📭 У тебя пока нет сохранённых конспектов. Нажми <b>«➕ Добавить конспект»</b>, чтобы создать первый.",
                reply_markup=get_main_menu(),
            )
            return

        await message.answer("📚 <b>Твои конспекты:</b>", reply_markup=get_main_menu())

        for idx, item in enumerate(user.knowledge_items, 1):
            preview = item.content if len(item.content) <= 120 else item.content[:117] + "..."
            await message.answer(
                f"<b>{idx}. {item.title}</b>\n<i>{preview}</i>",
                reply_markup=get_note_actions_kb(item.id_knowlenge_item),
            )
    except Exception as e:
        print(f"List Error: {e}")
        await message.answer("⚠️ Не удалось загрузить список конспектов.")
    finally:
        db.close()


# --- 4. Inline-кнопки: Чтение, Коррекция, Удаление ---
@router.callback_query(F.data.startswith("note_view:"))
async def cb_note_view(callback: CallbackQuery):
    note_id = int(callback.data.split(":")[1])
    db = SessionLocal()
    try:
        item = db.query(KnowledgeItem).filter(KnowledgeItem.id_knowlenge_item == note_id).first()
        if not item:
            await callback.answer("Конспект не найден", show_alert=True)
            return
        await callback.message.answer(
            f"📖 <b>{item.title}</b>\n\n{item.content}",
            reply_markup=get_note_actions_kb(item.id_knowlenge_item),
        )
        await callback.answer()
    finally:
        db.close()


@router.callback_query(F.data.startswith("note_edit:"))
async def cb_note_edit(callback: CallbackQuery, state: FSMContext):
    note_id = int(callback.data.split(":")[1])
    db = SessionLocal()
    try:
        item = db.query(KnowledgeItem).filter(KnowledgeItem.id_knowlenge_item == note_id).first()
        if not item:
            await callback.answer("Конспект не найден", show_alert=True)
            return

        await state.update_data(edit_note_id=note_id, old_title=item.title, old_content=item.content)
        await state.set_state(EditKnowledgeStates.waiting_for_new_title)
        await callback.message.answer(
            f"✏️ Редактируем: <b>{item.title}</b>\n\n"
            "Введи <b>новый заголовок</b> или отправь <code>-</code>, чтобы оставить текущий:",
            reply_markup=get_cancel_keyboard(),
        )
        await callback.answer()
    finally:
        db.close()


@router.message(EditKnowledgeStates.waiting_for_new_title)
async def process_new_title(message: Message, state: FSMContext):
    data = await state.get_data()
    raw_title = message.text.strip()
    new_title = data["old_title"] if raw_title == "-" else raw_title

    await state.update_data(new_title=new_title)
    await state.set_state(EditKnowledgeStates.waiting_for_new_content)
    await message.answer(
        "Теперь отправь <b>новый текст</b> конспекта или <code>-</code>, чтобы оставить текущий:",
        reply_markup=get_cancel_keyboard(),
    )


@router.message(EditKnowledgeStates.waiting_for_new_content)
async def process_new_content(message: Message, state: FSMContext):
    data = await state.get_data()
    raw_content = message.text.strip()
    new_content = data["old_content"] if raw_content == "-" else raw_content
    note_id = data["edit_note_id"]
    new_title = data["new_title"]

    db = SessionLocal()
    try:
        item = db.query(KnowledgeItem).filter(KnowledgeItem.id_knowlenge_item == note_id).first()
        if not item:
            await message.answer("⚠️ Конспект не найден в базе.", reply_markup=get_main_menu())
            return

        item.title = new_title
        item.content = new_content
        db.commit()
        await message.answer(
            f"✅ Конспект <b>«{new_title}»</b> обновлён!",
            reply_markup=get_main_menu(),
        )
    except Exception as e:
        db.rollback()
        print(f"Edit Error: {e}")
        await message.answer("⚠️ Ошибка при обновлении конспекта.", reply_markup=get_main_menu())
    finally:
        db.close()
        await state.clear()


@router.callback_query(F.data.startswith("note_del:"))
async def cb_note_delete_ask(callback: CallbackQuery):
    note_id = int(callback.data.split(":")[1])
    db = SessionLocal()
    try:
        item = db.query(KnowledgeItem).filter(KnowledgeItem.id_knowlenge_item == note_id).first()
        if not item:
            await callback.answer("Конспект уже удалён", show_alert=True)
            return

        await callback.message.answer(
            f"🗑 Удалить конспект <b>«{item.title}»</b>?",
            reply_markup=get_confirm_delete_kb(note_id),
        )
        await callback.answer()
    finally:
        db.close()


@router.callback_query(F.data.startswith("note_del_confirm:"))
async def cb_note_delete_confirm(callback: CallbackQuery):
    note_id = int(callback.data.split(":")[1])
    db = SessionLocal()
    try:
        item = db.query(KnowledgeItem).filter(KnowledgeItem.id_knowlenge_item == note_id).first()
        if item:
            title = item.title
            db.delete(item)
            db.commit()
            await callback.message.edit_text(f"🗑 Конспект <b>«{title}»</b> удалён.")
        else:
            await callback.message.edit_text("Конспект уже был удалён.")
        await callback.answer("Удалено")
    except Exception as e:
        db.rollback()
        print(f"Delete Error: {e}")
        await callback.answer("Ошибка удаления", show_alert=True)
    finally:
        db.close()


@router.callback_query(F.data == "note_del_cancel")
async def cb_note_delete_cancel(callback: CallbackQuery):
    await callback.message.edit_text("Удаление отменено.")
    await callback.answer()


# --- 5. Умный чат с AI-наставником ---
@router.message()
async def smart_chat_handler(message: Message, state: FSMContext):
    """Обработчик обычных сообщений для общения с AI-наставником на базе конспектов"""
    telegram_id = message.from_user.id
    user_question = message.text

    db = SessionLocal()
    try:
        user = _get_user_by_tg_id(db, telegram_id)
        context_notes = []
        if user and user.knowledge_items:
            context_notes = [
                f"Заголовок: {item.title}\nСодержание: {item.content}"
                for item in user.knowledge_items
            ]

        await message.bot.send_chat_action(chat_id=message.chat.id, action="typing")
        ai_response = await ask_ai_mentor(user_question, context_notes)
        await message.answer(ai_response)
    except Exception as e:
        print(f"Chat Error: {e}")
        await message.answer("⚠️ Произошла ошибка при обработке твоего сообщения.")
    finally:
        db.close()

    