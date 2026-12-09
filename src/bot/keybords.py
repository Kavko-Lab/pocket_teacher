from aiogram.types import (
    ReplyKeyboardMarkup,
    KeyboardButton,
    InlineKeyboardMarkup,
    InlineKeyboardButton,
)


def get_main_menu() -> ReplyKeyboardMarkup:
    """Главное меню внизу экрана"""
    return ReplyKeyboardMarkup(
        keyboard=[
            [
                KeyboardButton(text="➕ Добавить конспект"),
                KeyboardButton(text="📚 Мои конспекты"),
            ],
            [
                KeyboardButton(text="ℹ️ Помощь"),
            ],
        ],
        resize_keyboard=True,
    )


def get_cancel_keyboard() -> ReplyKeyboardMarkup:
    """Кнопка отмены во время пошагового ввода (FSM)"""
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="❌ Отмена")],
        ],
        resize_keyboard=True,
    )


def get_note_actions_kb(note_id: int) -> InlineKeyboardMarkup:
    """Inline-кнопки под каждым конспектом"""
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="📖 Читать", callback_data=f"note_view:{note_id}"),
                InlineKeyboardButton(text="✏️ Изменить", callback_data=f"note_edit:{note_id}"),
                InlineKeyboardButton(text="🗑 Удалить", callback_data=f"note_del:{note_id}"),
            ]
        ]
    )


def get_confirm_delete_kb(note_id: int) -> InlineKeyboardMarkup:
    """Подтверждение удаления конспекта"""
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="✅ Да, удалить", callback_data=f"note_del_confirm:{note_id}"),
                InlineKeyboardButton(text="❌ Отмена", callback_data="note_del_cancel"),
            ]
        ]
    )