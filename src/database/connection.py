import os
from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker


# load enviroment variables from .env file
load_dotenv()

# Путь к базе данных (создаст файл pocket_teach.db в корне проекта)
DB_PATH = os.getenv("DATABASE_URL")

# Создаем движок SQLAlchemy (вот эта переменная и нужна!)
engine = create_engine(DB_PATH, echo=True, connect_args={"check_same_thread": False})

# Фабрика сессий для работы с БД
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Базовый класс для моделей
Base = declarative_base()

def get_db():
    """Генератор сессий для безопасного подключения к базе данных"""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
        