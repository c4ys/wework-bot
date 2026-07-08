"""
Message pipeline — routes incoming messages through FaqPipeline or ToolPipeline.
"""
import logging

from app.config import settings

logger = logging.getLogger(__name__)


class FaqPipeline:
    """
    FAQ pipeline: vector search → confidence check → return answer or flag for transfer.
    """

    async def process(self, question: str) -> dict:
        """
        Process a customer question through the FAQ pipeline.

        Returns:
            {
                "matched": True/False,
                "entry_id": int | None,
                "content": str | None,
                "confidence": float | None,
                "action": "reply" | "transfer" | "fallback_to_llm",
            }
        """
        # TODO: implement vector search against KnowledgeEntry embeddings
        return {
            "matched": False,
            "entry_id": None,
            "content": None,
            "confidence": None,
            "action": "fallback_to_llm",
        }


class ToolPipeline:
    """
    Tool pipeline: LLM + MCP function calling for external system queries.
    Only active when LLM API is configured.
    """

    @property
    def is_configured(self) -> bool:
        return bool(settings.llm_api_base and settings.llm_api_key)

    async def process(self, question: str) -> dict:
        """
        Process a question through LLM + MCP tool calling.

        Returns:
            {
                "action": "reply" | "transfer",
                "content": str | None,
                "tool_called": str | None,
            }
        """
        if not self.is_configured:
            return {"action": "transfer", "content": None, "tool_called": None}

        # TODO: implement LLM function calling against configured MCP servers
        return {"action": "transfer", "content": None, "tool_called": None}


class MessageRouter:
    """
    Routes messages: FaqPipeline first → if unmatched → ToolPipeline → if still unmatched → transfer.
    """

    def __init__(self):
        self.faq = FaqPipeline()
        self.tool = ToolPipeline()

    async def route(self, question: str) -> dict:
        """Route a customer question and return the action to take."""
        # Step 1: try FAQ pipeline
        faq_result = await self.faq.process(question)
        if faq_result["action"] == "reply":
            return faq_result

        # Step 2: try LLM + MCP tool pipeline
        if self.tool.is_configured:
            tool_result = await self.tool.process(question)
            if tool_result["action"] == "reply":
                return tool_result

        # Step 3: transfer to human
        return {"action": "transfer", "content": None, "confidence": None}
