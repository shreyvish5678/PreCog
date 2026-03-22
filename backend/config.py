from __future__ import annotations

from pathlib import Path
from typing import Literal

from pydantic import BaseModel, Field


class ProviderRoute(BaseModel):
    provider: str = "heuristic"
    model: str = "default"
    command: str | None = None
    extra_args: list[str] = Field(default_factory=list)


class ChunkingConfig(BaseModel):
    target_tokens: int = 500
    overlap_messages: int = 3
    min_chunk_messages: int = 8


class RuntimeConfig(BaseModel):
    default_steps: int = 6
    retrieval_top_k: int = 5
    retrieval_hops: int = 2
    memory_decay_half_life_days: int = 45
    semantic_retrieval_weight: float = 0.18
    graph_expansion_weight: float = 0.12
    subconscious_temperature: float = 0.2
    conscious_temperature: float = 0.4
    persist_sessions: bool = True
    carry_state_between_turns: bool = True


class SimulationConfig(BaseModel):
    interruption_rate: float = 0.15
    blocker_rate: float = 0.25
    fatigue_per_step: float = 0.08
    progress_per_success: float = 0.22
    hesitation_rate: float = 0.12
    help_seeking_rate: float = 0.08
    task_switch_rate: float = 0.07


class StorageConfig(BaseModel):
    root_dir: Path = Field(default_factory=lambda: Path(".replica_data"))
    sessions_dirname: str = "sessions"
    workspaces_dirname: str = "workspaces"
    traces_dirname: str = "runs"


class ModelRoutingConfig(BaseModel):
    chunk_reader: ProviderRoute = Field(default_factory=ProviderRoute)
    feature_refiner: ProviderRoute = Field(default_factory=ProviderRoute)
    synthesizer: ProviderRoute = Field(default_factory=lambda: ProviderRoute(model="strong-reasoner"))
    subconscious_runtime: ProviderRoute = Field(
        default_factory=lambda: ProviderRoute(provider="gemini_openai", model="gemini-3-flash-preview")
    )
    conscious_runtime: ProviderRoute = Field(
        default_factory=lambda: ProviderRoute(provider="gemini_openai", model="gemini-3-flash-preview")
    )
    evaluator: ProviderRoute = Field(
        default_factory=lambda: ProviderRoute(provider="gemini_openai", model="gemini-3-flash-preview")
    )


class AppConfig(BaseModel):
    mode: Literal["local_files"] = "local_files"
    storage: StorageConfig = Field(default_factory=StorageConfig)
    chunking: ChunkingConfig = Field(default_factory=ChunkingConfig)
    runtime: RuntimeConfig = Field(default_factory=RuntimeConfig)
    simulation: SimulationConfig = Field(default_factory=SimulationConfig)
    routing: ModelRoutingConfig = Field(default_factory=ModelRoutingConfig)


DEFAULT_CONFIG = AppConfig()
