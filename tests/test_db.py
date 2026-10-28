import pytest

from src.database.connection import SessionLocal
from src.database.models import User, KnowledgeItem


def test_create_user_and_knowledge():
    """test the creation of a user and a knowledge item in the database"""
    db = SessionLocal()
    try:
        # Create a new unique user
        unique_telegram_id = 999888777

        # clear if a user with this telegram_id alreadt exists
        existing_user = db.query(User).filter(User.telegram_id == unique_telegram_id).first()
        if existing_user:
            db.delete(existing_user)
            db.commit()

        user = User(telegram_id=unique_telegram_id, username="pytest_user")
        db.add(user)
        db.commit()
        db.refresh(user)

        # verify that the user has been cuccessfully created
        assert user.id_user is not None
        assert user.username == "pytest_user"

        # add a knowledge item for the user
        item = KnowledgeItem(
            user_id=user.id_user,
            title="Test Knowledge_Item",
        content="This is a test knowledge item."
        )        
        db.add(item)
        db.commit()
        db.refresh(item)

        # verify that the knowledge item has been successfully created
        assert item.id_knowlenge_item is not None
        assert item.title == "Test Knowledge_Item"
        assert item.content == "This is a test knowledge item."

    finally:
        db.close()
