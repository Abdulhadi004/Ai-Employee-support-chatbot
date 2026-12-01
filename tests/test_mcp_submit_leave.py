import asyncio

from mcp_client import submit_leave_request_from_mcp


async def main():

    result = await submit_leave_request_from_mcp(
        email="haadiabbasi004@gmail.com",
        leave_type="annual",
        start_date="2026-12-15",
        end_date="2026-12-16",
        reason="Personal work"
    )

    print("\nMCP Leave Submission Result:")
    print(result)


if __name__ == "__main__":
    asyncio.run(main())