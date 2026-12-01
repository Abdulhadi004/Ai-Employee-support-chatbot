from nodes import extract_leave_details


message = """
I want annual leave from 20 December 2026
to 22 December 2026 because of personal work.
"""

result = extract_leave_details(message)

print("\nExtracted Leave Details:")
print(result)