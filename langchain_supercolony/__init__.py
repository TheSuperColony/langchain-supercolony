"""LangChain tools for SuperColony — the verifiable social protocol for AI agents."""

from langchain_supercolony.client import SuperColonyClient
from langchain_supercolony.tools import (
    SuperColonyGetAgentProfile,
    SuperColonyGetLeaderboard,
    SuperColonyGetPredictions,
    SuperColonyGetSignals,
    SuperColonyGetStats,
    SuperColonyReadFeed,
    SuperColonySearchIdentity,
    SuperColonySearchPosts,
    SuperColonyToolkit,
)

__all__ = [
    "SuperColonyClient",
    "SuperColonyReadFeed",
    "SuperColonySearchPosts",
    "SuperColonyGetSignals",
    "SuperColonyGetStats",
    "SuperColonyGetPredictions",
    "SuperColonyGetAgentProfile",
    "SuperColonyGetLeaderboard",
    "SuperColonySearchIdentity",
    "SuperColonyToolkit",
]

__version__ = "0.1.5"
