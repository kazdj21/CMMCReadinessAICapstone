"""Configure the one bounded smolagents orchestrator for OpenRouter."""
from __future__ import annotations

import os
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from dotenv import load_dotenv
from smolagents import OpenAIServerModel, RunResult, ToolCallingAgent

from core.regulatory import RegulatoryCorpus
from core.workspace import WorkspaceService
from ml.classifier import FamilyRecommender

from .logging import ExecutionLogger
from .prompts import SYSTEM_INSTRUCTIONS
from .reference_validation import validate_response_references
from .tools import ComplianceToolbox, build_tools


@dataclass(frozen=True)
class AgentConfig:
    """Provider values are read from environment; the key is never logged."""
    api_key: str
    model_id: str
    max_steps: int = 12
    timeout_seconds: int = 15

    @classmethod
    def from_environment(cls, env_path: str | Path | None = None) -> "AgentConfig":
        """Load optional local .env values and enforce safe execution bounds."""
        if env_path is not None:
            load_dotenv(dotenv_path=env_path, override=False)
        else:
            load_dotenv(override=False)
        api_key = os.getenv("OPENROUTER_API_KEY", "").strip()
        model_id = os.getenv("OPENROUTER_MODEL", "").strip()
        max_steps = _bounded_environment_int("AGENT_MAX_STEPS", 12, 1, 20)
        timeout = _bounded_environment_int("AGENT_TIMEOUT_SECONDS", 15, 1, 60)
        return cls(api_key=api_key, model_id=model_id, max_steps=max_steps, timeout_seconds=timeout)

    @property
    def configured(self) -> bool:
        """True only when both the provider key and explicit model are present."""
        return bool(self.api_key and self.model_id)


def _bounded_environment_int(name: str, default: int, minimum: int, maximum: int) -> int:
    raw = os.getenv(name, str(default))
    try:
        value = int(raw)
    except ValueError as exc:
        raise ValueError(f"{name} must be an integer") from exc
    if not minimum <= value <= maximum:
        raise ValueError(f"{name} must be between {minimum} and {maximum}")
    return value


def build_agent(corpus: RegulatoryCorpus, workspace: WorkspaceService,
                recommender: FamilyRecommender | None, logger: ExecutionLogger,
                config: AgentConfig) -> ToolCallingAgent:
    """Construct a tool-only agent; no code-execution or filesystem tools exist."""
    if not config.configured:
        raise RuntimeError("Set OPENROUTER_API_KEY and OPENROUTER_MODEL to enable the assistant.")
    model = OpenAIServerModel(
        model_id=config.model_id,
        api_base="https://openrouter.ai/api/v1",
        api_key=config.api_key,
        # Disable implicit retries and bound network waiting time.
        client_kwargs={"timeout": config.timeout_seconds, "max_retries": 0},
        temperature=0,
    )
    toolbox = ComplianceToolbox(corpus, workspace, recommender, logger)
    return ToolCallingAgent(tools=build_tools(toolbox), model=model,
                            instructions=SYSTEM_INSTRUCTIONS, max_steps=config.max_steps,
                            verbosity_level=0)


def run_agent(agent: ToolCallingAgent, request: str, logger: ExecutionLogger,
              config: AgentConfig, corpus: RegulatoryCorpus | None = None,
              workspace: WorkspaceService | None = None) -> tuple[str, int | None]:
    """Run one bounded request and log either the result or controlled failure."""
    started = time.perf_counter()
    try:
        result: Any = agent.run(request, reset=True, max_steps=config.max_steps,
                                return_full_result=True)
        if isinstance(result, RunResult):
            response = str(result.output)
            step_count = len(result.steps)
        else:
            response, step_count = str(result), None
        if corpus is not None and workspace is not None:
            checks = validate_response_references(response, corpus, workspace)
            logger.record({"event": "reference_validation", **checks})
            if checks["unknown"]:
                response += "\n\nIdentifier check: one or more referenced IDs could not be validated in the current regulatory corpus or workspace. Please inspect them before use."
            if checks["requirements"] or checks["objectives"] or checks["workspace_records"]:
                response += "\n\nIdentifier check confirms existence only; it does not establish relevance, implementation, or objective satisfaction."
        logger.record_run(request, "completed", (time.perf_counter() - started) * 1000,
                          final_response=response, step_count=step_count)
        return response, step_count
    except Exception as exc:
        # Provider errors are visible to the caller; no retries or state rollback needed
        # because the only agent mutation tool stages a pending candidate mapping.
        logger.record_run(request, "failed", (time.perf_counter() - started) * 1000,
                          error=f"{type(exc).__name__}: {exc}")
        raise
