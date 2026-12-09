from aiogram.fsm.state import State, StatesGroup


class AddKnowledgeStates(StatesGroup):
    """States for adding a knowledge item"""
    waiting_for_title = State()  # waiting for the title to be entered
    waiting_for_content = State()  # waiting for the content to be entered


class EditKnowledgeStates(StatesGroup):
    """States for editing a knowledge item"""
    waiting_for_new_title = State()  # waiting for the new title to be entered
    waiting_for_new_content = State()  # waiting for the new content to be entered  
