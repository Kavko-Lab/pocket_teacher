from src.database.connection import engine, Base
from src.database.models import User, KnowledgeItem

def init_database():
    """Initialize the database by creating all tables."""
    print("Creating all tables...")
    Base.metadata.create_all(bind=engine)
    print("All tables created successfully.")

if __name__ == "__main__":
    init_database()
