
import asyncio

from mcp_client import get_my_leave_requests_from_mcp


async def main():

    email = "haadiabbasi004@gmail.com"

    requests = await get_my_leave_requests_from_mcp(
        email=email,
        status_filter="all"
    )

    print("\nMCP Leave Requests Test:")

    if not requests:
        print("No leave requests found.")

    else:
        for request in requests:
            print("-------------------------")
            print("Request ID:", request["id"])
            print("Leave Type:", request["leave_type"])
            print("Start Date:", request["start_date"])
            print("End Date:", request["end_date"])
            print("Status:", request["status"])
            print("Reason:", request["reason"])


if __name__ == "__main__":
    asyncio.run(main())
