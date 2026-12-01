
import asyncio

from mcp_client import get_employee_profile_from_mcp


async def main():

    email = "haadiabbasi004@gmail.com"

    profile = await get_employee_profile_from_mcp(email)

    print("\nMCP Client Test Result:")
    print(profile)


if __name__ == "__main__":
    asyncio.run(main())
