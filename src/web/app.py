import streamlit as st
import sys
from pathlib import Path


# Добавляем корень проекта в PYTHONPATH, чтобы импорты из src работали корректно
root_dir = Path(__file__).resolve().parent.parent.parent
sys.path.append(str(root_dir))

from src.database.connection import SessionLocal
from src.database.models import User, KnowledgeItem
from src.services.llm import ask_ai_mentor
import asyncio


# PYTHONPATH=. streamlit run src/web/app.py
st.set_page_config(
    page_title="Pocket Teacher AI",
    page_icon="🎓",
    layout="centered"
)

st.title("🎓 Pocket Teacher — Твой AI-наставник")
st.write("Локальный помощник для учебы на базе твоих конспектов и Ollama (Llama 3).")

# --- Функция для получения или создания тестового пользователя в Streamlit ---
def get_or_create_web_user(db):
    # Для веб-версии возьмем фиксированного или дефолтного пользователя (например, telegram_id = 1000)
    web_telegram_id = 10005000
    user = db.query(User).filter(User.telegram_id == web_telegram_id).first()
    if not user:
        user = User(telegram_id=web_telegram_id, username="web_user")
        db.add(user)
        db.commit()
        db.refresh(user)
    return user

# --- Боковая панель: Управление конспектами ---
st.sidebar.header("📚 Твои конспекты")

db = SessionLocal()
try:
    current_user = get_or_create_web_user(db)
    
    with st.sidebar.form("add_note_form"):
        st.subheader("Добавить конспект")
        note_title = st.text_input("Заголовок темы")
        note_content = st.text_area("Содержание конспекта")
        submitted = st.form_submit_button("Сохранить в базу")
        
        if submitted and note_title and note_content:
            new_item = KnowledgeItem(
                user_id=current_user.id_user,
                title=note_title,
                content=note_content
            )
            db.add(new_item)
            db.commit()
            st.sidebar.success("Конспект успешно сохранен!")

    st.sidebar.divider()
    st.sidebar.subheader("Список сохраненного:")
    notes = db.query(KnowledgeItem).filter(KnowledgeItem.user_id == current_user.id_user).all()
    
    if notes:
        for idx, note in enumerate(notes, 1):
            with st.sidebar.expander(f"{idx}. {note.title}"):
                st.write(note.content)
    else:
        st.sidebar.info("Пока нет конспектов. Добавь первый выше!")

finally:
    db.close()


# --- Основная часть: Чат с AI-наставником ---
st.subheader("💬 Чат с наставником")

# Инициализируем историю сообщений в сессии Streamlit
if "messages" not in st.session_state:
    st.session_state.messages = []

# Выводим историю чата
for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

# Поле ввода нового сообщения
if user_input := st.chat_input("Задай вопрос по своим конспектам..."):
    # Добавляем сообщение пользователя в интерфейс
    st.session_state.messages.append({"role": "user", "content": user_input})
    with st.chat_message("user"):
        st.markdown(user_input)

    # Генерация ответа от ИИ
    with st.chat_message("assistant"):
        with st.spinner("ИИ думает и анализирует конспекты..."):
            # Читаем актуальные конспекты пользователя из базы
            db = SessionLocal()
            try:
                user = get_or_create_web_user(db)
                context_notes = [
                    f"Заголовок: {item.title}\nСодержание: {item.content}" 
                    for item in user.knowledge_items
                ]
                
                # Вызываем наш асинхронный сервис LLM через asyncio.run
                ai_response = asyncio.run(ask_ai_mentor(user_input, context_notes))
            finally:
                db.close()
            
            st.markdown(ai_response)
            st.session_state.messages.append({"role": "assistant", "content": ai_response})
          