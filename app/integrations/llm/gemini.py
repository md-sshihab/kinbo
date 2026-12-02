
import logging
from typing import Any

from google import genai
from google.genai import errors, types

from app.core.exceptions.errors import LLMUnavailableError
from app.integrations.llm.base import (
    ChatMessage,
    LLMReply,
    ToolRunner,
    ToolSpec,
)


ROLES = {"user": "user", "assistant": "model"}

MAX_TOOL_ROUNDS = 5

logger = logging.getLogger("uvicorn.error")


def to_contents(messages: list[ChatMessage]) -> list[types.Content]:
    return [
        types.Content(
            role=ROLES[m.role],
            parts=[types.Part.from_text(text=m.content)],
        )
        for m in messages
    ]


def to_gemini_tools(tools: list[ToolSpec]) -> list[types.Tool]:
    declarations = [
        types.FunctionDeclaration(
            name=tool.name,
            description=tool.description,
            parameters_json_schema=tool.parameters,
        )
        for tool in tools
    ]

    return [types.Tool(function_declarations=declarations)]


def describe_call(name: str, args: dict[str, Any]) -> str:
    return f"{name}({', '.join(f'{k}={v!r}' for k, v in args.items())})"


class GeminiProvider:
    def __init__(self, api_key: str, model: str) -> None:
        self.client = genai.Client(api_key=api_key)
        self.model = model

    async def chat(
        self,
        system: str,
        messages: list[ChatMessage],
    ) -> str:
        contents = to_contents(messages)

        try:
            response = await self.client.aio.models.generate_content(
                model=self.model,
                contents=contents,
                config=types.GenerateContentConfig(
                    system_instruction=system,
                ),
            )
        except errors.APIError as exc:
            logger.exception("Gemini API request failed")
            raise LLMUnavailableError(str(exc)) from exc

        return response.text or ""

    async def chat_with_tools(
        self,
        system: str,
        messages: list[ChatMessage],
        tools: list[ToolSpec],
        run_tool: ToolRunner,
    ) -> LLMReply:
        contents = to_contents(messages)

        config = types.GenerateContentConfig(
            system_instruction=system,
            tools=to_gemini_tools(tools),
        )

        tool_calls: list[str] = []
        allowed_tools = {tool.name for tool in tools}

        # Allow five tool execution rounds and one final model response.
        for round_no in range(1, MAX_TOOL_ROUNDS + 2):
            try:
                response = await self.client.aio.models.generate_content(
                    model=self.model,
                    contents=contents,
                    config=config,
                )
            except errors.APIError as exc:
                logger.exception("Gemini API request failed")
                raise LLMUnavailableError(str(exc)) from exc

            calls = response.function_calls or []

            if not calls:
                logger.info(
                    "[round %s] model answered with text",
                    round_no,
                )
                return LLMReply(
                    text=response.text or "",
                    tool_calls=tool_calls,
                )

            # Stop if the model requests more tools than allowed.
            if round_no > MAX_TOOL_ROUNDS:
                logger.warning("Maximum tool execution rounds reached.")
                break

            candidate = (
                response.candidates[0]
                if response.candidates
                else None
            )

            if candidate is None or candidate.content is None:
                raise LLMUnavailableError(
                    "Gemini returned tool calls without candidate content."
                )

            # Preserve the model response, including thought signatures.
            contents.append(candidate.content)

            results = []

            for call in calls:
                args = dict(call.args or {})
                tool_calls.append(describe_call(call.name, args))

                logger.info(
                    "[round %s] model requested tool: %s",
                    round_no,
                    call.name,
                )

                if call.name not in allowed_tools:
                    result = {"error": "Unknown tool requested."}
                else:
                    result = await run_tool(call.name, args)

                results.append(
                    types.Part.from_function_response(
                        name=call.name,
                        response=result,
                    )
                )

            contents.append(
                types.Content(
                    role="user",
                    parts=results,
                )
            )

        return LLMReply(
            text="Sorry, I couldn't finish that. Please ask in a simpler way.",
            tool_calls=tool_calls,
        )
