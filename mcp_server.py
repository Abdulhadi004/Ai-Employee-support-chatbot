
from fastmcp import FastMCP

from hr_db import (
    get_employee_by_email,
    list_leave_requests,
    create_leave_request,
    LeaveRequestOverlapError
)
from datetime import datetime

# Create the MCP server
mcp = FastMCP("Employee Support MCP Server")


@mcp.tool()
def get_employee_profile(email: str) -> dict:
    """
    Retrieve an employee profile using their email address.

    Returns employee code, name, email, department,
    job title, hire date, and employment status.
    """

    if not email or "@" not in email:
        return {"error": "A valid employee email is required."}

    employee = get_employee_by_email(
        email=email,
        active_only=False
    )

    if not employee:
        return {"error": "Employee record not found."}

    # Return only the fields required by the chatbot.
    return {
        "employee_code": employee["employee_code"],
        "first_name": employee["first_name"],
        "last_name": employee["last_name"],
        "email": employee["email"],
        "department": employee["department_name"],
        "job_title": employee["job_title"],
        "hire_date": employee["hire_date"],
        "is_active": bool(employee["is_active"])
    }


@mcp.tool()
def get_my_leave_requests(
    email: str,
    status_filter: str = "all"
) -> list[dict]:
    """
    Retrieve leave requests belonging to the authenticated employee.

    Status filter can be all, pending, approved, or rejected.
    """

    if not email or "@" not in email:
        return {"error": "A valid employee email is required."}

    if status_filter not in {
        "all", "pending", "approved", "rejected"
    }:
        return {"error": "Invalid leave request status filter."}

    # Find employee using their email
    employee = get_employee_by_email(
        email=email,
        active_only=True
    )

    if not employee:
        return {"error": "Active employee record not found."}

    # Retrieve only this employee's leave requests
    requests = list_leave_requests(
        employee_id=employee["id"],
        status_filter=status_filter
    )

    return requests

@mcp.tool()
def submit_leave_request(
    email: str,
    leave_type: str,
    start_date: str,
    end_date: str,
    reason: str = ""
) -> dict:
    """
    Submit a leave request for an active employee.

    Leave type must be annual, sick, or unpaid.
    Dates must use YYYY-MM-DD format.
    """

    # Validate employee email
    if not email or "@" not in email:
        return {"error": "A valid employee email is required."}

    # Validate leave type
    if leave_type not in {"annual", "sick", "unpaid"}:
        return {"error": "Invalid leave type."}

    # Validate dates
    try:
        start = datetime.strptime(start_date, "%Y-%m-%d").date()
        end = datetime.strptime(end_date, "%Y-%m-%d").date()
    except (ValueError, TypeError):
        return {
            "error": "Invalid date format. Use YYYY-MM-DD."
        }

    if start > end:
        return {
            "error": "Start date cannot be after end date."
        }

    # Find the active employee
    employee = get_employee_by_email(
        email=email,
        active_only=True
    )

    if not employee:
        return {
            "error": "Active employee record not found."
        }

    # Submit the request
    try:
        request_id = create_leave_request(
            employee_id=employee["id"],
            leave_type=leave_type,
            start_date=start_date,
            end_date=end_date,
            reason=reason.strip() or None
        )

        return {
            "success": True,
            "message": "Leave request submitted successfully.",
            "request_id": request_id,
            "leave_type": leave_type,
            "start_date": start_date,
            "end_date": end_date,
            "status": "pending"
        }

    except LeaveRequestOverlapError:
        return {
            "error": (
                "You already have a pending or approved "
                "leave request overlapping these dates."
            )
        }

    except Exception as e:
        print(f"Leave submission error: {e}")
        return {
            "error": "Unable to submit the leave request."
        }

if __name__ == "__main__":
    mcp.run(transport="stdio")