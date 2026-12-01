from uuid import uuid4

from chat_db import create_conversation
from nodes import prepare_leave_confirmation


conversation_id = str(uuid4())

# Create a real conversation first
create_conversation(
    user_id=1,
    conversation_id=conversation_id,
    title="Leave confirmation test"
)

test_state = {
    "message": (
        "I want annual leave from 20 December 2026 "
        "to 22 December 2026 because of personal work."
    ),
    "conversation_id": conversation_id,
    "user_id": 1,
    "employee_email": "haadiabbasi004@gmail.com"
}

result = prepare_leave_confirmation(test_state)

print("\nChatbot Confirmation:")
print(result["response"])