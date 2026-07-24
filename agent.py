import asyncio
import json
import re

from autogen_agentchat.agents import AssistantAgent
from autogen_agentchat.messages import TextMessage, ToolCallExecutionEvent
from autogen_ext.models.openai import AzureOpenAIChatCompletionClient

import config
from excel_tools import check_value_overlap, get_schema_info, merge_files
from prompts import SYSTEM_PROMPT, build_task

JSON_BLOCK_RE = re.compile(r"```json\s*(\{.*?\})\s*```", re.S)


def _build_agent() -> tuple[AssistantAgent, AzureOpenAIChatCompletionClient]:
    model_client = AzureOpenAIChatCompletionClient(
        azure_deployment=config.AZURE_OPENAI_DEPLOYMENT,
        model=config.AZURE_OPENAI_MODEL,
        api_version=config.AZURE_OPENAI_API_VERSION,
        azure_endpoint=config.AZURE_OPENAI_ENDPOINT,
        api_key=config.AZURE_OPENAI_API_KEY,
    )
    agent = AssistantAgent(
        name="merge_analyst",
        model_client=model_client,
        tools=[get_schema_info, check_value_overlap, merge_files],
        system_message=SYSTEM_PROMPT,
        reflect_on_tool_use=True,
        max_tool_iterations=10,
    )
    return agent, model_client


async def _run_async(file1_name: str, file2_name: str, instructions: str) -> dict:
    agent, model_client = _build_agent()
    task = build_task(file1_name, file2_name, instructions)

    result = await agent.run(task=task)

    tool_findings = []
    report = ""
    for message in result.messages:
        if isinstance(message, ToolCallExecutionEvent):
            for execution_result in message.content:
                tool_findings.append({"tool": execution_result.name, "result": execution_result.content})
        elif isinstance(message, TextMessage) and message.source == "merge_analyst":
            report = message.content.replace("TERMINATE", "").strip()

    await model_client.close()

    decision = None
    match = JSON_BLOCK_RE.search(report)
    if match:
        try:
            decision = json.loads(match.group(1))
        except json.JSONDecodeError:
            decision = None
        report = report[: match.start()].strip()

    return {"tool_findings": tool_findings, "report": report, "decision": decision}


def run_merge_agent(file1_name: str, file2_name: str, instructions: str) -> dict:
    """Run the AutoGen merge-analyst agent on the two dataframes already registered via
    excel_tools.set_dataframes(). Returns {tool_findings, report, decision}, where
    `decision` is the parsed JSON block (merged, merge_key_file1/2, confidence, join_type)
    or None if the agent didn't produce a valid one."""
    return asyncio.run(_run_async(file1_name, file2_name, instructions))
