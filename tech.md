# PreCog Technical Architecture

## 1. What PreCog Actually Is

PreCog is a local-first orchestration system for one core problem:

1. take structured people context
2. turn that context into executable persona packages
3. rank who should lead or support a task
4. simulate multiple futures in isolated sandboxes
5. return the highest-confidence execution playbook

It is not a generic chatbot shell. The product is built around workflows, state, memory, branching, ranking, and artifact generation.

There are two input modes:

- dossier-native mode: `persons/<name>/*.md` is the source of truth
- corpus-native mode: raw chat logs are ingested, optionally enriched with RocketRide, and then compiled into agents

The primary product path is dossier-native mode.

## 2. Core Product Flow

At a high level, the live path looks like this:

```mermaid
flowchart LR
    A["Local people context (`persons/`)"] --> B["Dossier compiler"]
    B --> C["Replica packages + bootstrap files"]
    C --> D["Task-fit selector"]
    D --> E["Top-ranked candidate"]
    E --> F["Branch simulator"]
    F --> G["Winning branch"]
    G --> H["Execution playbook"]
```

The corpus path adds RocketRide before compilation:

```mermaid
flowchart LR
    A["Chat logs"] --> B["Normalizer / ingestor"]
    B --> C["RocketRide people-context pipeline"]
    C --> D["Structured people context"]
    D --> E["Corpus compiler"]
    E --> F["Replica packages"]
```

## 3. Backend Architecture

The backend is organized around a few distinct subsystems.

### 3.1 API layer

FastAPI exposes routes for:

- corpus registration and compilation
- dossier compilation
- task ranking
- orchestration
- runtime response/simulation
- evaluation

The main user-facing orchestration endpoints are:

- `POST /api/dossiers/compile`
- `POST /api/tasks/rank`
- `POST /api/orchestrations`

### 3.2 Service layer

`backend/services.py` builds a shared service container:

- `CorpusCompilerService`
- `DossierCompilerService`
- `ReplicaRuntimeService`
- `DossierOrchestratorService`
- `EvaluatorService`

These all share the same `LocalJsonStore`, so compile/runtime/orchestration artifacts are persisted under the same storage root.

### 3.3 Storage layer

The product uses a local JSON-backed artifact store.

Key persisted locations:

- `.replica_data/replicas/<person_id>/`
- `.replica_data/corpora/<corpus_id>/`
- `.replica_data/orchestrations/<orchestration_id>.json`
- `.replica_data/task_fit/<task_fit_id>.json`
- `.replica_data/workspaces/<task_fit_id>/<strategy>/`

This storage design matters because the system is not just generating text. It is generating:

- compiled agent packages
- bootstrap workspaces
- branch traces
- artifact ledgers
- session histories
- playbooks

## 4. Dossier-Native Compiler

The dossier compiler reads `persons/<name>/` directories and maps markdown documents into a normalized internal representation.

Expected dossier dimensions include:

- identity
- values
- goals
- fears
- motivations
- constraints
- decision style
- relationships
- communication style
- current state
- memory

The compiler then synthesizes a `ReplicaPackage` with multiple internal sub-models.

### 4.1 `PersonCore`

This is the stable identity layer:

- display name
- identity narrative
- trait scores
- values
- fears
- work-style signals

It is the foundation for fit ranking and first-person self-view generation.

### 4.2 `AbilityProfile`

This captures execution ability rather than personality alone.

It infers abilities like:

- technical breadth
- systems thinking
- communication
- outreach
- debugging
- product sense
- emotional intelligence

These values feed directly into the task-fit selector.

### 4.3 `RelationshipAdapters`

This layer captures how the person behaves relative to others:

- who they trust
- who they defer to
- who energizes them
- who creates friction

This is used when generating collaboration plans and failure-risk analysis.

### 4.4 `StateModel`

This is not fixed identity; it is current operating state.

It captures things like:

- energy
- burnout
- motivation
- confidence
- empathy available
- stress reactivity

This matters because PreCog does not just ask “who is smartest?” It asks “who is most likely to execute well under these exact conditions?”

### 4.5 `StyleProfile`

This is how the person tends to speak, structure output, and communicate.

It helps:

- first-person simulation feel coherent
- downstream runtime outputs stay persona-aligned
- UI-facing analysis summaries remain grounded

### 4.6 `MemoryGraph`

The system stores explicit memory items and edges between them.

Memory types can include:

- episodic memories
- semantic beliefs
- social memories
- procedural patterns

This memory graph is later retrieved by the runtime to support branch-local reasoning.

### 4.7 Conscious vs subconscious split

The product intentionally separates:

- `ConsciousSelfView`
- `SubconsciousDossier`

The conscious layer is the filtered self-facing view the runtime can “see.”
The subconscious layer contains hidden tensions, triggers, failure tendencies, and latent drivers.

This matters because the simulator should behave like a person with hidden incentives, not like a fully transparent scorecard.

### 4.8 Bootstrap files

After compilation, the system materializes first-person agent bootstrap files:

- `AGENTS.md`
- `SOUL.md`
- `IDENTITY.md`
- `MEMORY.md`
- `CURRENT_STATE.md`

These files are used to shape runtime workspaces in a Hermes/OpenClaw-style pattern:

- stable per-agent identity
- explicit memory surfaces
- isolated workspace state
- first-person execution posture

## 5. Task-Fit Ranking

Before branch simulation, the orchestrator ranks all compiled candidates for the task.

This is handled by the selector in `backend/runtime/orchestrator.py`.

### 5.1 Explicit dimensions

The selector scores each person on:

- `technical_fit`
- `urgency_fit`
- `communication_outreach_fit`
- `ambiguity_tolerance`
- `persistence_stamina_fit`
- `collaboration_fit`
- `pressure_failure_risk`

These are persisted, not hidden.

### 5.2 Weighted scoring

The final rank is computed by weighted aggregation, with `pressure_failure_risk` negatively weighted.

This is one of the key differences between PreCog and “vibes-based” agent ranking:

- strong technical ability alone is not enough
- strong confidence alone is not enough
- high output potential can still lose if burnout risk or pressure collapse is too high

### 5.3 Output of ranking

The selector returns:

- per-dimension scores
- total score
- confidence
- rationale
- likely failure mode

The ranked list becomes the input to orchestration.

## 6. Orchestrator

The orchestrator is the system’s central planner.

Its job is:

1. compile dossiers
2. rank all candidates
3. choose the top-ranked candidate
4. run branch simulation for that candidate
5. compare branches
6. emit the execution playbook

The current product intentionally chooses one winning candidate in v1 instead of running full combinatorial team search.

## 7. Branch Simulation Model

The branch simulator is where PreCog becomes more than a scoring engine.

Each branch gets:

- its own isolated workspace directory
- bootstrap files copied in
- branch-local trace files
- branch-local artifact ledger
- branch-local state evolution

### 7.1 Supported action families

The current branch engine supports actions like:

- `plan`
- `code`
- `debug`
- `ask_for_help`
- `market`
- `delegate`
- `ship`
- `pivot`
- `rest`
- `overreach`

### 7.2 Branch step structure

Every branch step records:

- step index
- intent
- attempted action
- execution backend
- workspace snapshot reference
- environment response
- state delta
- artifact delta
- backend notes
- branch notes

This is much richer than a linear chat transcript. It is closer to a lightweight execution simulator with traceable state transitions.

### 7.3 Environment validation

The environment is not a dummy echo layer.

It evaluates whether the attempted action should:

- succeed
- partially succeed
- fail
- backfire

based on:

- time remaining
- task shape
- hidden state
- prior actions
- claimed artifacts
- collaboration assumptions
- risk posture

### 7.4 Branch outcomes

Each branch tracks:

- progress
- quality
- completion likelihood
- artifact production
- burnout pressure
- morale/confidence effects
- relationship effects
- pending tasks

The branch winner is not “the most active branch.” It is the branch with the strongest overall outcome score.

## 8. Backend Reasoning Stack

The reasoning stack is hybrid.

### 8.1 Gemini

Gemini is the default backend reasoning provider.

The backend uses the OpenAI-compatible Gemini endpoint:

- base URL: `https://generativelanguage.googleapis.com/v1beta/openai/`
- model default: `gemini-3-flash-preview`

Gemini is used for:

- conscious action generation
- subconscious reflection
- evaluator similarity scoring

If Gemini is unavailable, the system falls back to heuristic logic.

### 8.2 Hermes on Codex

Hermes is used as the preferred agentic planning backend.

In this product, Hermes is used for:

- branch proposal deepening
- higher-quality step generation
- planning-oriented sandbox reasoning

Hermes is connected through Codex OAuth rather than a raw API key path.

### 8.3 Python fallback

The orchestrator always retains a pure Python fallback path.

That means:

- the product does not hard-fail if Hermes is missing
- branch scoring and state transitions remain owned by Python
- external backends can advise, but they do not own the source of truth

## 9. RocketRide Integration

RocketRide is deliberately narrow in this system.

It is used only on the corpus ingestion path, not the main orchestration runtime.

### 9.1 Why RocketRide is there

The idea is:

- raw chat logs are noisy
- extracting grounded people context from them is a separate problem
- RocketRide is used as the pipeline layer for that extraction

### 9.2 Current RocketRide pipeline

The committed pipeline is:

- `webhook`
- `question`
- `llm_gemini`
- `response`

The compiler builds a structured plain-text prompt containing:

- goal
- output contract
- corpus metadata
- normalized chat messages

RocketRide then returns structured `people` JSON, which the corpus compiler merges into:

- ranking boosts
- memory items
- deployment recommendations
- compiled replica context

### 9.3 Why it is not in the main runtime

The dossier/orchestrator product needs deterministic local orchestration more than another external execution layer.

So RocketRide is currently scoped to:

- corpus understanding
- people-context extraction

not:

- main branch simulation
- final runtime loop ownership

## 10. Frontend Architecture

The frontend is a React + Vite app designed to feel like a consumer-facing product, not an internal debug console.

Main routes:

- `/`
- `/demo`

### 10.1 Demo flow

The demo is staged:

- scenario
- profiles
- ranking
- team plan
- futures
- playbook

The UI now updates as the workflow progresses through backend phases:

- preparing
- compiling
- ranking
- branching
- complete

This is important because orchestration is not a single instant call from the user’s perspective.

### 10.2 UI principles

The UI intentionally hides:

- raw backend logs
- storage paths
- internal JSON dumps
- backend trace noise

Instead it shows:

- who should lead
- who should support
- why
- what happened in each branch
- what the final execution playbook is

This is aligned with the product positioning: customer-facing decision support, not developer tooling.

### 10.3 Current limitation

The current frontend updates by workflow stage and then shows branch traces after orchestration returns.

It does not yet stream every branch step live over SSE or WebSocket while the orchestration call is in flight.

That would be a natural next step if we want true live branch playback.

## 11. Safety and Product Constraints

Several constraints are built into the system:

- no real external side effects occur during simulation
- deployment, outreach, recruiting, and launches are simulated environment outcomes
- hidden state is not shown to the conscious runtime
- private `persons/`, chat logs, and runtime artifacts are ignored by git

This keeps the system usable as a prediction-and-planning product instead of an unsafe autonomous actor.

## 12. Why This Is Different From A Chatbot Wrapper

The main differentiators are structural:

- dossier compiler instead of ad hoc prompt stuffing
- explicit fit ranking instead of vibe-based selection
- isolated branch sandboxes instead of one linear answer
- environment validation instead of unconstrained roleplay
- execution playbook output instead of just commentary
- multi-system architecture with storage, memory, runtime policy, and persistence

In short:

PreCog is not “ask an LLM who should do the task.”

It is:

- compile people into runtime packages
- score task fit
- simulate multiple futures
- select the best branch
- reverse that branch into a playbook a real team can execute

## 13. Current State Of The Product

What is already built:

- dossier-native compilation
- corpus-native compilation
- task-fit ranking
- branch simulation with isolated workspaces
- Hermes-backed planning path
- Gemini-backed reasoning path
- RocketRide corpus enrichment path
- customer-facing frontend
- local artifact persistence

What is not fully built yet:

- live per-step streaming in the UI
- multi-person combinatorial team search
- real-time collaborative sessions
- richer environment models for external dependencies
- full production auth / multi-tenant hosting

## 14. Vision Direction

The natural end-state of this architecture is a full “team foresight engine”:

- ingest dossiers, chat logs, interviews, planning notes, and work artifacts
- learn how a team really behaves under pressure
- simulate multiple futures before committing to a plan
- recommend ownership, sequencing, fallback moves, and intervention points
- close the loop with actual execution data

That would move PreCog from a strong local prototype into a true operating system for team-level decision quality.
