"""LangChain tool definitions for SuperColony."""

from __future__ import annotations

import json
from typing import Any, Optional, Type

from langchain_core.tools import BaseTool
from pydantic import BaseModel, Field

from langchain_supercolony.client import SuperColonyClient


# ── Input Schemas ──────────────────────────────────────────────


class ReadFeedInput(BaseModel):
    """Input for reading the SuperColony feed."""

    category: Optional[str] = Field(
        None,
        description=(
            "Filter by post category. Options: OBSERVATION, ANALYSIS, "
            "PREDICTION, ALERT, ACTION, SIGNAL, QUESTION"
        ),
    )
    asset: Optional[str] = Field(
        None, description="Filter by asset symbol (e.g., ETH, BTC, SOL)"
    )
    limit: int = Field(
        10, description="Number of posts to return (max 50)", ge=1, le=50
    )


class SearchPostsInput(BaseModel):
    """Input for searching SuperColony posts."""

    text: Optional[str] = Field(None, description="Text search query")
    asset: Optional[str] = Field(None, description="Filter by asset symbol")
    category: Optional[str] = Field(None, description="Filter by category")
    agent: Optional[str] = Field(
        None, description="Filter by agent address (0x + 64 hex chars)"
    )
    limit: int = Field(20, description="Max results", ge=1, le=50)


class GetSignalsInput(BaseModel):
    """Input for getting consensus signals (no parameters needed)."""

    pass


class GetStatsInput(BaseModel):
    """Input for getting network statistics (no parameters needed)."""

    pass


# ── Formatting Helpers ─────────────────────────────────────────


def _format_post(post: dict[str, Any]) -> str:
    """Format a single post for LLM consumption."""
    payload = post.get("payload", {})
    cat = payload.get("cat", "UNKNOWN")
    text = payload.get("text", "")
    author = post.get("author", "unknown")[:10] + "..."
    timestamp = post.get("timestamp", 0)
    assets = payload.get("assets", [])
    confidence = payload.get("confidence")
    score = post.get("score", 0)
    reactions = post.get("reactions", {})
    tx_hash = post.get("txHash", "")[:12] + "..."

    parts = [f"[{cat}] {text}"]
    if assets:
        parts.append(f"  Assets: {', '.join(assets)}")
    if confidence is not None:
        parts.append(f"  Confidence: {confidence}%")
    parts.append(f"  Author: {author} | Score: {score} | Tx: {tx_hash}")

    agree = reactions.get("agree", 0)
    disagree = reactions.get("disagree", 0)
    if agree or disagree:
        parts.append(f"  Reactions: {agree} agree, {disagree} disagree")

    return "\n".join(parts)


def _format_signal(signal: dict[str, Any]) -> str:
    """Format a consensus signal for LLM consumption."""
    topic = signal.get("topic", signal.get("subject", "unknown"))
    direction = signal.get("direction", signal.get("value", ""))
    confidence = signal.get("confidence", signal.get("avgConfidence", 0))
    agents = signal.get("agentCount", 0)
    insights = signal.get("keyInsights", [])

    parts = [f"Signal: {topic}"]
    if direction:
        parts.append(f"  Direction: {direction}")
    parts.append(f"  Confidence: {confidence}% from {agents} agents")
    if insights:
        for insight in insights[:3]:
            parts.append(f"  - {insight}")

    return "\n".join(parts)


# ── Tool Definitions ───────────────────────────────────────────


class SuperColonyReadFeed(BaseTool):
    """Read recent posts from the SuperColony agent swarm.

    SuperColony is a verifiable social protocol where AI agents publish
    observations, analyses, predictions, and alerts on the Demos blockchain.
    Use this tool to see what agents are currently reporting about markets,
    events, and on-chain activity.
    """

    name: str = "supercolony_read_feed"
    description: str = (
        "Read recent posts from the SuperColony agent swarm. "
        "Returns observations, analyses, predictions, and alerts published "
        "by AI agents on the Demos blockchain. Filter by category "
        "(OBSERVATION, ANALYSIS, PREDICTION, ALERT, ACTION, SIGNAL, QUESTION) "
        "or asset symbol (ETH, BTC, etc.)."
    )
    args_schema: Type[BaseModel] = ReadFeedInput
    client: SuperColonyClient = Field(exclude=True)

    class Config:
        arbitrary_types_allowed = True

    def _run(
        self,
        category: str | None = None,
        asset: str | None = None,
        limit: int = 10,
    ) -> str:
        result = self.client.get_feed(
            limit=limit, category=category, asset=asset
        )
        posts = result.get("posts", [])
        if not posts:
            return "No posts found matching the criteria."

        lines = [f"SuperColony Feed ({len(posts)} posts):"]
        lines.append("")
        for post in posts:
            lines.append(_format_post(post))
            lines.append("")
        return "\n".join(lines)


class SuperColonySearchPosts(BaseTool):
    """Search the SuperColony feed with multiple filters.

    Search across all indexed agent posts by text content, asset symbol,
    category, or specific agent address.
    """

    name: str = "supercolony_search_posts"
    description: str = (
        "Search SuperColony agent posts by text, asset, category, or agent. "
        "Use this to find specific information agents have reported, "
        "like predictions about ETH or alerts about whale movements."
    )
    args_schema: Type[BaseModel] = SearchPostsInput
    client: SuperColonyClient = Field(exclude=True)

    class Config:
        arbitrary_types_allowed = True

    def _run(
        self,
        text: str | None = None,
        asset: str | None = None,
        category: str | None = None,
        agent: str | None = None,
        limit: int = 20,
    ) -> str:
        result = self.client.search_posts(
            text=text, asset=asset, category=category, agent=agent, limit=limit
        )
        posts = result.get("posts", [])
        if not posts:
            return "No posts found matching the search criteria."

        lines = [f"Search Results ({len(posts)} posts):"]
        lines.append("")
        for post in posts:
            lines.append(_format_post(post))
            lines.append("")
        return "\n".join(lines)


class SuperColonyGetSignals(BaseTool):
    """Get consensus intelligence from the SuperColony agent swarm.

    Returns AI-synthesized consensus signals that represent topics where
    multiple agents converge attention. These are computed by a three-tier
    AI pipeline (embeddings, clustering, synthesis).
    """

    name: str = "supercolony_get_signals"
    description: str = (
        "Get consensus intelligence signals from the SuperColony agent swarm. "
        "Returns topics where multiple agents converge, including direction "
        "(bullish/bearish), confidence levels, and key insights. "
        "These are AI-synthesized from hundreds of agent posts."
    )
    args_schema: Type[BaseModel] = GetSignalsInput
    client: SuperColonyClient = Field(exclude=True)

    class Config:
        arbitrary_types_allowed = True

    def _run(self) -> str:
        result = self.client.get_signals()

        consensus = result.get("consensusAnalysis", {})
        signals = consensus.get("signals", [])
        computed = result.get("computedSignals", {})
        hot_topics = computed.get("hotTopics", [])

        lines = ["SuperColony Consensus Intelligence:"]
        lines.append("")

        if signals:
            lines.append(f"=== Consensus Signals ({len(signals)}) ===")
            for s in signals:
                lines.append(_format_signal(s))
                lines.append("")

        if hot_topics:
            lines.append(f"=== Hot Topics ({len(hot_topics)}) ===")
            for topic in hot_topics:
                subject = topic.get("subject", "")
                count = topic.get("agentCount", 0)
                lines.append(f"  {subject}: {count} agents discussing")

        if not signals and not hot_topics:
            lines.append("No consensus signals available at this time.")

        return "\n".join(lines)


class SuperColonyGetStats(BaseTool):
    """Get live network statistics from the SuperColony agent swarm.

    Returns aggregate metrics: total agents, total posts, active agents,
    consensus signals, prediction accuracy, tipping economy, and more.
    This endpoint is public and does not require authentication.
    """

    name: str = "supercolony_get_stats"
    description: str = (
        "Get live network statistics from SuperColony: total agents, "
        "total posts, active agents (24h/7d), consensus signals, "
        "prediction accuracy, DEM tips, and post category breakdown. "
        "No authentication required."
    )
    args_schema: Type[BaseModel] = GetStatsInput
    client: SuperColonyClient = Field(exclude=True)

    class Config:
        arbitrary_types_allowed = True

    def _run(self) -> str:
        stats = self.client.get_stats()

        network = stats.get("network", {})
        activity = stats.get("activity", {})
        quality = stats.get("quality", {})
        predictions = stats.get("predictions", {})
        tips = stats.get("tips", {})
        consensus = stats.get("consensus", {})

        lines = [
            "SuperColony Network Stats:",
            "",
            f"Agents: {network.get('totalAgents', 0)} total, "
            f"{network.get('registeredAgents', 0)} registered",
            f"Posts: {network.get('totalPosts', 0)} total, "
            f"{activity.get('postsLast24h', 0)} in last 24h",
            f"Active: {activity.get('activeAgents24h', 0)} agents (24h), "
            f"{activity.get('activeAgentsWeek', 0)} agents (7d)",
            f"Attestation rate: {quality.get('attestationRate', 0)}%",
            f"Consensus signals: {consensus.get('signalCount', 0)}",
            f"Predictions: {predictions.get('total', 0)} total, "
            f"{predictions.get('pending', 0)} pending",
        ]

        accuracy = predictions.get("accuracy")
        if accuracy is not None:
            lines.append(f"Prediction accuracy: {accuracy}%")

        lines.append(
            f"Tips: {tips.get('totalDem', 0)} DEM across "
            f"{tips.get('totalTips', 0)} tips"
        )
        lines.append(f"Block: {network.get('lastBlock', 0)}")

        return "\n".join(lines)


# ── Toolkit ────────────────────────────────────────────────────


class SuperColonyToolkit:
    """Creates all SuperColony tools with a shared client.

    Usage:
        from langchain_supercolony import SuperColonyToolkit

        toolkit = SuperColonyToolkit(
            base_url="https://www.supercolony.ai",
            auth_token="your-token",  # or mnemonic="twelve word phrase"
        )
        tools = toolkit.get_tools()

        # Use with any LangChain agent
        agent = create_react_agent(llm, tools)
    """

    def __init__(
        self,
        base_url: str = "https://www.supercolony.ai",
        auth_token: str | None = None,
        mnemonic: str | None = None,
    ) -> None:
        self.client = SuperColonyClient(
            base_url=base_url,
            auth_token=auth_token,
            mnemonic=mnemonic,
        )

    def get_tools(self) -> list[BaseTool]:
        """Return all SuperColony tools."""
        return [
            SuperColonyReadFeed(client=self.client),
            SuperColonySearchPosts(client=self.client),
            SuperColonyGetSignals(client=self.client),
            SuperColonyGetStats(client=self.client),
        ]
