
import json
from pathlib import Path

from langchain.mcp import MCPAdapter


async def get_employee_profile_from_mcp(email: str):

    server_path = Path(__file__).resolve().with_name(
        "mcp_server.py"
    )

    async with MCPAdapter(server_path) as adapter:

        tools = await adapter.list_tools()

        profile_tool = next(
            (
                tool for tool in tools
                if tool.name == "get_employee_profile"
            ),
            None
        )

        if profile_tool is None:
            raise RuntimeError(
                "MCP employee profile tool was not found."
            )

        result = await profile_tool.ainvoke({
            "email": email
        })

        # MCP returns content blocks.
        if isinstance(result, list):

            text_content = next(
                (
                    item.get("text")
                    for item in result
                    if item.get("type") == "text"
                ),
                None
            )

            if not text_content:
                raise RuntimeError(
                    "MCP returned no employee profile."
                )

            profile = json.loads(text_content)

        elif isinstance(result, str):
            profile = json.loads(result)

        else:
            raise RuntimeError(
                "Unexpected MCP response format."
            )

        if "error" in profile:
            raise RuntimeError(profile["error"])

        return profile


async def get_my_leave_requests_from_mcp(
    email: str,
    status_filter: str = "all"
):
    server_path = Path(__file__).resolve().with_name(
        "mcp_server.py"
    )

    async with MCPAdapter(server_path) as adapter:

        tools = await adapter.list_tools()

        leave_tool = next(
            (
                tool for tool in tools
                if tool.name == "get_my_leave_requests"
            ),
            None
        )

        if leave_tool is None:
            raise RuntimeError(
                "MCP leave requests tool was not found."
            )

        result = await leave_tool.ainvoke({
            "email": email,
            "status_filter": status_filter
        })

        if isinstance(result, list):
            text_content = next(
                (
                    item.get("text")
                    for item in result
                    if item.get("type") == "text"
                ),
                None
            )

            if not text_content:
                return []

            data = json.loads(text_content)

        elif isinstance(result, str):
            data = json.loads(result)

        else:
            raise RuntimeError(
            "Unexpected MCP response format."
            )

        if isinstance(data, dict) and "error" in data:
            raise RuntimeError(data["error"])

        return data

async def submit_leave_request_from_mcp(
    email: str,
    leave_type: str,
    start_date: str,
    end_date: str,
    reason: str = ""
):
    server_path = Path(__file__).resolve().with_name(
        "mcp_server.py"
    )

    async with MCPAdapter(server_path) as adapter:

        tools = await adapter.list_tools()

        submit_tool = next(
            (
                tool for tool in tools
                if tool.name == "submit_leave_request"
            ),
            None
        )

        if submit_tool is None:
            raise RuntimeError(
                "MCP leave submission tool was not found."
            )

        result = await submit_tool.ainvoke({
            "email": email,
            "leave_type": leave_type,
            "start_date": start_date,
            "end_date": end_date,
            "reason": reason
        })

        if isinstance(result, list):

            text_content = next(
                (
                    item.get("text")
                    for item in result
                    if item.get("type") == "text"
                ),
                None
            )

            if not text_content:
                raise RuntimeError(
                    "MCP returned no submission result."
                )

            data = json.loads(text_content)

        elif isinstance(result, str):
            data = json.loads(result)

        else:
            raise RuntimeError(
                "Unexpected MCP response format."
            )

        if isinstance(data, dict) and "error" in data:
            raise RuntimeError(data["error"])

        if not isinstance(data, dict) or not data.get("success"):
            raise RuntimeError(
                "Leave request submission was not successful."
            )

        return data