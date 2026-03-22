# Replica Agent Technical Implementation

## Goal

This document explains how to build the replica system in concrete technical terms.

It answers:

- how to extract the person model from chat logs
- what exact data objects to create
- how to implement the hidden `subconscious` layer
- how to implement the visible `conscious` agent
- how to keep the conscious agent unaware of its internal files and scoring system
- how to run the replica through task simulations and branch strategies

The target is not a prompt that says "act like Navilan."

The target is:

**a compiled human-replica runtime with protected internal state, first-person reasoning, and branchable task execution.**

## Core Technical Decision

Build the system as:

```text
Offline compiler
-> Person package
-> Hidden runtime state engine
-> Conscious first-person LLM agent
-> Action executor / environment
-> Memory updater
-> Branch orchestrator
```

The most important implementation choice is:

- `Subconscious layer` = mostly deterministic code plus optional structured hidden-model appraisal
- `Conscious layer` = LLM that only sees a filtered first-person self-view

Do **not** make two free-form chat agents argue with each other as "one mind."

## Recommended Stack

### MVP stack

- `Backend`: Python + FastAPI
- `Database`: Postgres
- `Vector store`: pgvector on Postgres
- `Queue`: Redis + Celery or just synchronous jobs initially
- `LLM`: Gemini API with structured JSON outputs
- `Embeddings`: Gemini embeddings or a separate embedding model
- `Feature extraction`: Python, spaCy, scikit-learn, pandas
- `Task sandbox`: local workspace or containerized repo

### Scale stack

- `Orchestration`: Temporal or a durable workflow engine
- `Task runners`: isolated Docker workers
- `Branch execution`: per-branch sandbox containers
- `Tracing`: OpenTelemetry or Langfuse
- `Blob storage`: S3 / GCS for logs and snapshots

## High-Level Architecture

```mermaid
flowchart LR
  subgraph Offline["Offline Compilation"]
    I["Chat / work data ingest"]
    F["Feature extraction"]
    L["Latent inference"]
    P["Person package compiler"]
  end

  subgraph Storage["Storage"]
    DB["Postgres + pgvector"]
    OBJ["Blob store"]
  end

  subgraph Runtime["Runtime"]
    ORCH["Orchestrator"]
    SSE["Subconscious State Engine"]
    MEM["Memory Retriever"]
    PROJ["Felt-State Projector"]
    CWA["Conscious Workspace Agent"]
    EXEC["Action Executor"]
    ENV["Task / simulation environment"]
    UPD["Memory + state updater"]
  end

  I --> F --> L --> P
  P --> DB
  P --> OBJ
  DB --> ORCH
  ORCH --> MEM
  ORCH --> SSE
  MEM --> SSE
  SSE --> PROJ
  PROJ --> CWA
  CWA --> EXEC
  EXEC --> ENV
  ENV --> UPD
  UPD --> DB
  UPD --> SSE
```

## Exact Technical Objects To Create

The extraction system should compile a `Person Package`.

### 1. `person_core`

Stable identity and trait object.

```json
{
  "person_id": "navilan",
  "identity_narrative": [
    "I care about building ambitious things.",
    "I hate vague answers and lost momentum."
  ],
  "traits": {
    "warmth": 0.58,
    "directness": 0.84,
    "assertiveness": 0.76,
    "curiosity": 0.79,
    "patience": 0.41,
    "conflict_avoidance": 0.32,
    "risk_tolerance": 0.71,
    "conscientiousness_proxy": 0.74,
    "emotional_openness": 0.47
  },
  "values": {
    "speed": 0.86,
    "craft": 0.78,
    "autonomy": 0.91,
    "truth": 0.81,
    "harmony": 0.36,
    "recognition": 0.63
  },
  "fears": {
    "failure": 0.81,
    "stagnation": 0.74,
    "loss_of_control": 0.77,
    "embarrassment": 0.42
  },
  "work_style": {
    "visible_progress_bias": 0.84,
    "scope_cutting_bias": 0.59,
    "overengineering_tendency": 0.44,
    "help_seeking_delay": 0.61
  }
}
```

### 2. `ability_profile`

This should be separate from personality.

```json
{
  "person_id": "navilan",
  "abilities": {
    "verbal_reasoning": 0.81,
    "systems_thinking": 0.77,
    "working_memory_baseline": 0.68,
    "learning_speed": 0.74,
    "emotional_intelligence": 0.57
  },
  "skills": {
    "frontend": 0.78,
    "backend": 0.63,
    "product_sense": 0.82,
    "debugging": 0.72,
    "writing": 0.69
  }
}
```

### 3. `relationship_adapters`

This is how the same person shifts by context.

```json
{
  "person_id": "navilan",
  "adapters": {
    "peer": {
      "directness_delta": 0.10,
      "hedging_delta": -0.08
    },
    "manager": {
      "directness_delta": -0.15,
      "approval_sensitivity_delta": 0.20
    },
    "close_friend": {
      "warmth_delta": 0.23,
      "self_disclosure_delta": 0.19
    }
  }
}
```

### 4. `state_params`

This controls how the hidden state changes.

```json
{
  "person_id": "navilan",
  "baselines": {
    "energy": 0.73,
    "stress": 0.29,
    "focus": 0.66,
    "confidence": 0.61,
    "motivation": 0.77,
    "empathy_available": 0.59,
    "burnout": 0.18
  },
  "dynamics": {
    "stress_reactivity": 0.71,
    "stress_recovery": 0.34,
    "energy_depletion": 0.41,
    "energy_recovery": 0.29,
    "confidence_gain": 0.38,
    "confidence_drop": 0.52,
    "burnout_accumulation": 0.47,
    "burnout_recovery": 0.18,
    "help_seeking_threshold": 0.69,
    "defensiveness_threshold": 0.62
  }
}
```

### 5. `memory_graph`

Use both vector retrieval and structured graph edges.

```json
{
  "memory_id": "mem_123",
  "person_id": "navilan",
  "type": "episodic",
  "summary": "I rushed a project before and paid for it with bugs late in the process.",
  "valence": -0.42,
  "salience": 0.81,
  "tags": ["shipping", "overreach", "technical_debt"],
  "participants": ["self"],
  "created_at": "2026-03-22T00:00:00Z"
}
```

### 6. `style_profile`

Used only for language rendering.

```json
{
  "person_id": "navilan",
  "style": {
    "avg_message_tokens": 26,
    "question_rate": 0.24,
    "hedging_rate": 0.09,
    "certainty_rate": 0.31,
    "emoji_rate": 0.01,
    "uses_lists": true,
    "bluntness": 0.72
  },
  "favorite_patterns": [
    "What I need is",
    "The main thing is",
    "This needs to"
  ]
}
```

## Exact Extraction Pipeline

The pipeline should be a compiler, not a prompt chain.

### Step 1: ingest and normalize

Inputs:

- chat logs
- timestamps
- sender/receiver
- thread/channel metadata
- optional commits, docs, PR comments, tickets

Normalize into:

```json
{
  "message_id": "m1",
  "speaker": "navilan",
  "recipient": "peer_42",
  "timestamp": "2026-03-22T09:11:00Z",
  "channel": "discord",
  "context": "work",
  "text": "..."
}
```

### Step 2: deterministic feature extraction

Implement a Python pipeline that computes:

- token count
- sentence count
- type-token ratio
- punctuation counts
- emoji count
- question marks
- exclamation usage
- apology terms
- gratitude terms
- hedging terms
- certainty terms
- profanity terms
- sentiment proxies
- emotional lexicon hits
- response latency
- burstiness
- interruption patterns
- topic clusters

Tools:

- `spaCy`
- `pandas`
- `scikit-learn`
- `sentence-transformers` or Gemini embeddings
- custom regex / lexicon extractors

### Step 3: learned / LLM inference

Use the LLM only to infer the things that raw counters cannot capture well:

- values hierarchy
- identity themes
- fear structure
- work-style biases
- likely stress triggers
- likely self-story
- likely task preferences

Important:

- require structured JSON output
- request evidence snippets
- ask for confidence per field

### Step 4: merge signals

Combine deterministic and inferred signals into a single score:

```text
final_score =
  w_observed * observed_score
  + w_model * inferred_score
```

Example:

```text
warmth =
  0.55 * observed_warmth_markers
  + 0.45 * llm_estimated_warmth
```

### Step 5: build relationship-specific profiles

Create separate subprofiles by recipient class:

- manager
- peer
- direct report
- friend
- customer

This is important because the same person does not talk the same way to everyone.

### Step 6: compile person package

Output:

- `person_core.json`
- `ability_profile.json`
- `relationship_adapters.json`
- `state_params.json`
- `style_profile.json`
- `memory_graph` records

## Database Design

### Tables

Use Postgres tables like:

- `persons`
- `person_core`
- `ability_profiles`
- `relationship_adapters`
- `state_params`
- `person_state`
- `memory_items`
- `memory_edges`
- `branch_runs`
- `branch_events`
- `task_runs`
- `actions`
- `outcomes`

### Recommended columns

`person_state`

- `person_id`
- `branch_id`
- `energy`
- `stress`
- `focus`
- `confidence`
- `motivation`
- `defensiveness`
- `empathy_available`
- `burnout`
- `morale`
- `updated_at`

`branch_runs`

- `branch_id`
- `person_id`
- `strategy_name`
- `task_id`
- `status`
- `score`
- `started_at`
- `ended_at`

## Runtime Implementation

At runtime, the replica should be implemented as four separate modules.

### Module 1: `Memory Retriever`

Responsibilities:

- retrieve relevant episodic memories
- retrieve semantic self-beliefs
- retrieve relationship memories
- rank memories by salience, recency, and task relevance

Implementation:

- vector search for semantic similarity
- graph lookups for social/identity relevance
- weighted reranking

Output:

- `retrieved_memories[]`

### Module 2: `Subconscious State Engine`

This should be code-first.

#### Best implementation

- Python service
- deterministic formulas
- hidden state in Postgres or Redis
- optional small LLM call for subtle appraisal only

#### Responsibilities

- update stress
- update energy
- update focus
- update confidence
- update empathy availability
- update motivation
- update burnout
- compute salience
- compute threat level
- compute bias vector

#### Why code-first

- stable
- debuggable
- cheap
- consistent
- easy to trace

If the hidden layer is pure LLM, it will drift too much.

### Module 3: `Felt-State Projector`

This converts hidden state into what the conscious agent can "feel."

Example input:

```json
{
  "energy": 0.31,
  "stress": 0.77,
  "focus": 0.42,
  "confidence": 0.48,
  "defensiveness": 0.61
}
```

Example output:

```json
{
  "felt_state": [
    "I feel low-energy.",
    "I feel pressure building.",
    "My patience is reduced.",
    "I want visible progress quickly."
  ],
  "biases": [
    "shorter planning horizon",
    "higher scope-cutting tendency",
    "reduced empathy"
  ]
}
```

This is what protects the illusion of first-person selfhood.

The conscious agent sees:

- felt experience
- not raw hidden metrics

### Module 4: `Conscious Workspace Agent`

This is the visible replica.

Responsibilities:

- think in first person
- decide next action
- generate speech
- generate plans
- choose whether to continue, ask for help, rest, or cut scope

Important:

- it should not know about internal score files
- it should not know about confidence weights
- it should not know about sibling branches
- it should not know about the hidden formula engine

It should only know:

- who it is
- what it remembers
- how it currently feels
- what task it is trying to accomplish

## How To Keep The Conscious Agent Unaware

This is a system boundary problem.

### Rule 1: never mount internal files into the conscious context

The conscious agent should never see:

- `person_core_raw.json`
- `state_params.json`
- `branch_scores.json`
- evaluation files
- calibration evidence
- hidden-state formulas

Those stay server-side only.

### Rule 2: prompt assembly happens in the backend

The conscious agent should receive a compiled prompt payload like:

```json
{
  "self_view": "...",
  "felt_state": ["I feel under pressure."],
  "memories": ["I tend to lose patience when blocked."],
  "task": "...",
  "allowed_actions": ["plan", "respond", "ask_question", "write_code"]
}
```

It should not receive raw database records.

### Rule 3: tool access must be limited

If the conscious agent is an actual coding agent:

- allow access to the task workspace only
- do not allow access to internal persona storage
- do not allow access to orchestration logs
- do not allow access to sibling branch state

### Rule 4: the agent writes intentions, not internal state

The conscious agent should output structured intentions:

```json
{
  "action_type": "write_code",
  "reasoning_summary": "I want to get a visible UI working first.",
  "target": "frontend",
  "confidence": 0.63
}
```

The hidden layer then updates internal state.

### Rule 5: conscious self-view must be first-person

Store a compiled `self_view.md` or JSON blob for runtime use:

```text
I care about moving fast and making visible progress.
I get frustrated when there is avoidable ambiguity.
I usually prefer direct, actionable answers.
When I am overloaded, I become shorter and less patient.
```

This is what the conscious agent sees as "self."

## Example Prompt Assembly

### Hidden backend inputs

- `person_core`
- `state_params`
- `current_person_state`
- `retrieved_memories`
- `relationship_adapter`
- `task_state`

### Conscious prompt payload

```text
You are responding as yourself.

Who you are:
- You care about speed, visible progress, and autonomy.
- You dislike vague back-and-forth.
- You can become impatient when blocked.

How you feel right now:
- You feel moderately stressed.
- You feel your patience dropping.
- You want progress quickly.

Relevant memories:
- I have been burned before by overengineering too early.
- I gain momentum from shipping something visible.

Current task:
- Build the first version of the PDF summarizer MVP.

Return:
1. next action
2. why you are taking it
3. message/plan in your natural style
```

## Exact State Update Flow

At every runtime step:

### Step 1

Load:

- current `person_state`
- `task_state`
- `branch_state`

### Step 2

Retrieve:

- relevant memories
- relationship context
- recent events

### Step 3

Run subconscious update:

```python
def update_hidden_state(state, event, params):
    state.stress = clamp(
        state.stress
        + event.blocker_pressure * params.stress_reactivity
        - event.progress_relief * params.stress_recovery
    )
    state.energy = clamp(
        state.energy
        - event.effort_cost * params.energy_depletion
        + event.break_gain * params.energy_recovery
    )
    state.confidence = clamp(
        state.confidence
        + event.success_signal * params.confidence_gain
        - event.failure_signal * params.confidence_drop
    )
    state.burnout = clamp(
        state.burnout
        + event.chronic_overload * params.burnout_accumulation
        - event.recovery * params.burnout_recovery
    )
    return state
```

### Step 4

Project hidden state into felt state.

### Step 5

Call conscious agent.

### Step 6

Parse the action JSON.

### Step 7

Execute the action in the environment.

### Step 8

Write:

- action log
- outcome log
- memory update
- new person state

## If The Agent Is Doing Real Technical Work

If you want the replica to actually build products:

- every branch gets its own repo workspace
- the conscious agent gets only that workspace
- internal replica data stays outside the workspace
- state updates happen in the backend after every tool result

### Example

Branch 1 workspace:

- `/sandboxes/branch_1/app/*`

Internal protected files:

- `/internal/person_packages/navilan/*`

The conscious agent should only see the sandbox, not the internal persona files.

## Branch Orchestration

To test multiple strategies:

- clone the same `person_core`
- clone the same `state_params`
- initialize similar starting state
- apply different `strategy_overlay`
- run isolated loops

### Strategy overlay example

```json
{
  "strategy_name": "safe_mvp",
  "planning_horizon_multiplier": 1.10,
  "scope_cut_bias": 0.22,
  "technical_debt_tolerance": 0.18,
  "visible_progress_reward": 0.52
}
```

### Branch isolation rules

- separate workspace
- separate branch state
- separate memory updates
- no cross-branch visibility

## Scoring And Evaluation

After each branch finishes, score:

- task completion
- runtime
- error count
- code quality proxy
- branch confidence
- burnout cost
- social fallout if relevant

Example:

```text
branch_score =
  0.30 * completion
  + 0.20 * quality
  + 0.15 * time_efficiency
  + 0.15 * reliability
  + 0.10 * strategic_fit
  - 0.10 * burnout_cost
```

## Suggested File / Service Layout

```text
/backend
  /api
  /compiler
    ingest.py
    features.py
    infer.py
    compile_person.py
  /runtime
    state_engine.py
    felt_state.py
    memory_retriever.py
    conscious_prompt.py
    action_executor.py
    branch_orchestrator.py
    scorer.py
  /schemas
    person_core.py
    state.py
    memory.py
    action.py
  /prompts
    infer_values.txt
    infer_identity.txt
    conscious_runtime.txt
  /workers
    branch_worker.py
```

## Practical Build Order

### Phase 1

Build the compiler:

- ingest logs
- extract deterministic features
- infer structured `person_core`
- store memories

### Phase 2

Build the runtime:

- hidden state engine
- felt-state projector
- conscious prompt assembly

### Phase 3

Build one simulation:

- one task
- one branch
- one action loop

### Phase 4

Add branching:

- 3 strategy overlays
- isolated branch state
- scorer

### Phase 5

Add real code execution:

- per-branch repo sandbox
- tool execution traces
- result-based state updates

## Best Technical Interpretation Of Your Idea

The cleanest implementation is:

**compile a protected person package from real signals, run a hidden state engine that continuously updates the person's inner condition, and expose only a first-person felt self-view to a conscious LLM agent that acts in the world without seeing its underlying mechanics.**

That is how you technically create a human-like replica instead of just a roleplay prompt.
