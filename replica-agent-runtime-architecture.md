# Replica Agent Runtime Architecture

## Purpose

This document explains exactly how to turn the `Replica Agent Blueprint` into a working runtime system.

It focuses on two things:

1. `Mathematical analysis output`
   What structured information must be extracted from chat logs and related signals to make a usable replica.
2. `Runtime agent architecture`
   How to construct the replica as a first-person agent that changes over time and behaves like a human under work, stress, motivation shifts, fatigue, and emotional pressure.

This file also evaluates the idea of using:

- a `subconscious layer`
- and a `conscious layer`

to simulate one person more accurately.

## The Main Goal

The product we are building is not:

- a static persona prompt
- a generic chatbot with copied tone
- a literal AGI

The product is:

**a first-person, human-grounded replica system with hidden internal state, memory, and decision dynamics that can be run through tasks and branching simulations.**

## Final Position On The "Subconscious Agent" Idea

### Short answer

Yes, this is a good engineering direction, with one important correction:

You should not build it as:

- two fully independent agents pretending to be one person

You should build it as:

- `one person architecture`
- with a hidden `Subconscious State Engine`
- and a visible `Conscious Deliberation Agent`

### Why

This is closer to neuroscience and cognitive science than a single flat prompt.

Humans do not consciously compute:

- stress equations
- energy depletion
- appraisal weights
- prediction error updates
- many emotional biases

Those processes are mostly hidden from introspection and only partially available to awareness.

So the best architecture is:

```text
Hidden state engine
-> produces urges, biases, salience, emotional pressure, resource constraints
-> feeds conscious workspace
-> conscious agent reasons, plans, speaks, and acts
```

### Scientific support for this architecture

- `Global workspace` style theories suggest many specialized processes operate in parallel outside awareness and selected contents become globally accessible for conscious reasoning/report.
- `Dual-process` research supports a distinction between fast/automatic and slower/deliberate processing.
- `Predictive processing` models suggest the brain continuously predicts and updates its internal and external models through hierarchical prediction/error loops.
- `Interoception` research shows bodily state affects decision-making, especially under arousal and reward/threat conditions.

This does **not** prove a literal second hidden "agent" in the brain.

But it strongly supports using:

- a hidden computational layer
- plus a conscious deliberative layer

as a practical engineering abstraction.

### Recommended language

Avoid:

- "two minds"
- "two separate people inside the agent"
- "true subconscious copy"

Prefer:

- `Subconscious State Engine`
- `Hidden Appraisal Layer`
- `Internal State Model`
- `Conscious Workspace Agent`

## The Core Runtime Architecture

```mermaid
flowchart LR
  D["Source Data\nchat logs, work artifacts, metadata"] --> M["Mathematical Analysis Layer"]
  M --> C["PersonCore"]
  M --> MG["MemoryGraph"]
  M --> SB["State Baselines"]
  M --> RA["Relationship Adapters"]

  subgraph Runtime["Runtime Replica System"]
    E["Environment / Task State"]
    SSE["Subconscious State Engine\nhidden math + appraisal + regulation"]
    CWA["Conscious Workspace Agent\nfirst-person reasoning and language"]
    ACT["Action Executor"]
    MEM["Memory Updater"]
  end

  C --> SSE
  MG --> SSE
  SB --> SSE
  RA --> SSE
  E --> SSE
  SSE --> CWA
  CWA --> ACT
  ACT --> E
  ACT --> MEM
  MEM --> MG
  E --> MEM
  MEM --> SSE
```

## Exactly What The Mathematical Analysis Must Produce

The mathematical analysis layer is not just "scores."

It should produce the complete state needed to initialize a replica.

### Output 1: `PersonCore`

These are the relatively stable properties of the person.

#### Identity

- identity themes
- self-story
- role anchors
- self-esteem vulnerabilities
- pride anchors

#### Trait baselines

- warmth
- directness
- assertiveness
- curiosity
- patience
- conscientiousness proxy
- openness proxy
- conflict avoidance
- emotional openness
- perfectionism
- risk tolerance

#### Values hierarchy

- autonomy
- competence
- relatedness
- status
- truth
- harmony
- safety
- loyalty
- craft / quality
- speed / momentum
- recognition

#### Fear / insecurity structure

- fear of failure
- fear of rejection
- fear of embarrassment
- fear of losing control
- fear of disappointing others
- fear of conflict
- fear of stagnation

#### Ability profile

- verbal reasoning
- systems thinking
- working memory baseline
- learning speed
- technical breadth
- technical depth
- debugging skill
- planning depth
- emotional intelligence
- communication skill

#### Work style

- speed-first vs quality-first
- visible progress bias
- overengineering tendency
- asks for help early vs late
- scope cutting tendency
- recovery after failure
- initiative level
- ambiguity tolerance

#### Communication signature

- message length
- punctuation style
- hedging rate
- certainty rate
- emotional expressiveness
- humor style
- filler phrases
- favorite phrasing patterns

### Output 2: `RelationshipAdapters`

Humans are context-sensitive.

The same person behaves differently with:

- friend
- manager
- peer
- direct report
- customer
- parent
- stranger

So the mathematical layer should create deltas such as:

```json
{
  "with_manager": {
    "directness_delta": -0.18,
    "hedging_delta": 0.12,
    "approval_sensitivity_delta": 0.20,
    "defensiveness_trigger_delta": 0.15
  }
}
```

### Output 3: `StateBaselines`

These are baseline values and recovery/decay parameters for dynamic variables.

#### Dynamic baseline variables

- baseline energy
- baseline mood
- baseline stress
- baseline confidence
- baseline empathy availability
- baseline focus
- baseline motivation
- baseline trust defaults
- baseline burnout risk

#### Dynamic update parameters

- stress reactivity
- stress recovery rate
- energy depletion rate
- energy recovery rate
- confidence gain from success
- confidence loss from failure
- empathy loss under cognitive load
- burnout accumulation rate
- burnout recovery rate
- defensiveness threshold
- help-seeking threshold

### Output 4: `MemoryGraph`

The analysis layer should extract structured memories.

#### Semantic self-memory

- who I am
- what I believe I am good at
- what I dislike
- what I usually do under pressure
- what I care about most

#### Episodic memory

- important events
- arguments
- failures
- wins
- humiliations
- breakthroughs
- trust-building moments

#### Social memory

- trust by person
- resentment by person
- closeness by person
- admiration by person
- obligation by person

#### Procedural memory

- how I start work
- how I debug
- how I ask for help
- how I respond to blockers

### Output 5: `Behavioral Formulas`

The analysis layer should not just output raw scores.
It should output parameters for equations.

Example:

```json
{
  "stress_reactivity": 0.72,
  "stress_recovery": 0.35,
  "confidence_gain": 0.42,
  "confidence_drop_from_public_failure": 0.77,
  "help_seeking_threshold": 0.68,
  "burnout_accumulation": 0.49
}
```

These become the hidden mechanics of the runtime system.

## Exact Data Flow: Logs To Replica

```text
Chat logs
-> segmentation by context, counterpart, time
-> feature extraction
-> latent variable inference
-> confidence weighting
-> PersonCore + StateBaselines + MemoryGraph + RelationshipAdapters
-> runtime replica
```

### Step 1: segmentation

Split the corpus by:

- speaker
- counterpart
- time
- channel
- emotional intensity
- task type
- relationship type

### Step 2: feature extraction

Compute:

- lexical features
- syntax features
- timing features
- emotional markers
- discourse behavior
- conflict patterns
- reassurance patterns
- help-seeking patterns
- task vocabulary
- topic clusters

### Step 3: latent inference

Use LLMs plus rule-based features to estimate:

- values
- fears
- goals
- identity themes
- attachment-like interaction tendencies
- stress triggers
- work style

### Step 4: calibration

Each inferred variable gets:

- score
- confidence
- context dependence
- evidence references

### Step 5: runtime object construction

Build:

- `PersonCore`
- `RelationshipAdapters`
- `StateBaselines`
- `MemoryGraph`
- `BehavioralFormulaParams`

## Exact Runtime Design

The runtime should be implemented as **one person system with hidden internal machinery**.

### Layer A: Subconscious State Engine

This layer is hidden from direct user-facing conversation.

It is responsible for:

- resource tracking
- bodily/interoceptive proxy state
- threat appraisal
- salience assignment
- confidence update
- emotional reactivity
- regulation effects
- habit pressure
- biasing action selection

It does **not** talk directly to the outside world.

#### Inputs

- PersonCore
- StateBaselines
- current PersonState
- task/environment state
- retrieved memories
- relationship context

#### Outputs

- updated hidden state
- conscious-access summary
- action biases
- urgency/salience ranking
- likely emotional tone pressure

### Layer B: Conscious Workspace Agent

This is the agent that:

- speaks
- plans
- reasons
- reflects
- decides the next explicit move

It should operate in `first person`.

It should not be told:

- "you are a simulation"
- "your stress formula is 0.71"
- "the subconscious agent changed your weights"

Instead, it receives a felt-state summary, similar to human introspection:

- "I feel low-energy and a bit impatient"
- "I feel under pressure and want visible progress"
- "I am becoming defensive"
- "I don't fully trust this person"

This is a very important design choice.

Humans are not aware of their exact math, but they are often aware of:

- fatigue
- urgency
- stress
- irritation
- confidence shifts
- social tension

So the conscious agent should get a **coarse introspective summary**, not the raw hidden variables.

### Layer C: Action Executor

This layer applies actions to the environment.

Examples:

- write code
- ask a question
- simplify scope
- reject feedback
- rest
- escalate blocker
- continue grinding

It updates:

- task state
- time state
- progress
- bug count
- social consequences
- emotional consequences

### Layer D: Memory Updater

After every significant event:

- create episodic memory
- update trust if social event
- strengthen or weaken self-belief
- reinforce procedural habits
- mark successes and failures

## The Agentic Loop

This is the main loop that runs the human replica.

```text
1. Observe environment and task
2. Retrieve relevant memories
3. Hidden appraisal and state update
4. Generate conscious felt-state summary
5. Conscious agent decides next action in first person
6. Execute action
7. Simulate consequences
8. Update memory
9. Repeat
```

### Expanded loop

```text
for each step:
  observe(task_state, social_state, time_state)
  memories = retrieve_relevant_memory(context)
  hidden_state = subconscious_update(person_core, hidden_state, task_state, memories)
  felt_state = summarize_for_conscious_workspace(hidden_state)
  intention = conscious_agent.plan(person_core, felt_state, memories, task_state)
  outcome = environment.execute(intention)
  hidden_state = apply_outcome(hidden_state, outcome)
  memory_graph = update_memory(memory_graph, intention, outcome)
  if done or failed: stop
```

## Exact Hidden-State Variables

These are the variables the hidden engine should own.

### Resource and physiology proxies

- energy
- sleep debt
- fatigue
- circadian phase
- cognitive load
- working memory load

### Affective state

- mood valence
- emotional intensity
- stress/arousal
- frustration
- anxiety
- anger activation
- shame activation

### Social state

- trust
- perceived support
- threat level
- status threat
- defensiveness
- empathy availability
- fairness perception

### Motivational state

- motivation intensity
- perceived autonomy
- perceived competence
- perceived relatedness
- meaning alignment
- urgency

### Slow-burn state

- morale
- burnout
- cynicism distance
- self-efficacy

## Exact Mathematical Update Rules

These formulas are the recommended starting point.

### Threat appraisal

```text
threat_t =
  sigmoid(
    a1 * uncertainty
  + a2 * deadline_pressure
  + a3 * status_risk
  + a4 * social_conflict
  + a5 * fear_activation
  - a6 * perceived_control
  - a7 * support
  )
```

### Energy

```text
energy_t+1 =
  clamp(
    energy_t
  + sleep_gain
  + break_gain
  + progress_reward
  - effort_cost
  - stress_cost
  - context_switch_cost
  + circadian_adjustment
  )
```

### Focus

```text
focus_t+1 =
  clamp(
    focus_t
  + motivation_boost
  + clarity_bonus
  - interruption_cost
  - stress_penalty
  - fatigue_penalty
  - working_memory_overload_penalty
  )
```

### Confidence

```text
confidence_t+1 =
  clamp(
    confidence_t
  + success_signal
  + mastery_memory_bonus
  - failure_signal
  - criticism_penalty
  - comparison_penalty
  )
```

### Empathy availability

```text
empathy_available_t+1 =
  clamp(
    empathy_trait
  * trust_level
  * regulation_capacity
  * (1 - acute_threat)
  * (1 - overload)
  )
```

### Defensiveness

```text
defensiveness_t+1 =
  clamp(
    defensiveness_t
  + criticism_intensity * shame_sensitivity
  + status_risk
  - trust_buffer
  - regulation_effect
  )
```

### Motivation

```text
motivation_t+1 =
  clamp(
    motivation_t
  + autonomy_satisfaction
  + competence_satisfaction
  + relatedness_satisfaction
  + meaning_alignment
  - coercion_cost
  - repeated_failure_cost
  - burnout_penalty
  )
```

### Burnout

```text
burnout_t+1 =
  clamp(
    burnout_t
  + chronic_stress
  + low_control
  + overload_duration
  + sleep_debt
  + value_conflict
  - recovery
  - support
  - meaningful_progress
  )
```

### Reasoning depth

```text
reasoning_depth_t =
  base_reasoning
  * energy_t
  * focus_t
  * (1 - stress_t)
  * (1 - burnout_t)
  * confidence_modulator
```

## How The Hidden Layer Affects The Conscious Agent

The conscious agent should not see raw math.

Instead, the hidden layer maps hidden state into:

### Felt-state summary

- "I am tired"
- "I feel a deadline pressure spike"
- "I feel low patience"
- "I feel unusually confident right now"
- "I feel socially threatened"

### Salience priorities

- fix blocker now
- seek reassurance
- protect status
- preserve energy
- push for visible progress

### Biases

- shorten planning horizon
- become more risk-averse
- become more blunt
- stop exploring alternatives
- ask for help
- cut scope

This is the bridge between hidden math and conscious behavior.

## How The Replica Should Behave In A Task

### Example task

Build a PDF summarizer MVP in one day.

### Runtime behavior

1. The environment gives the task.
2. The hidden state engine evaluates:
   - time pressure
   - skill match
   - memory of similar past tasks
   - current energy and stress
3. The conscious agent gets a felt-state summary:
   - "I feel urgency and want visible progress"
   - "I am slightly overloaded"
4. The conscious agent picks an action:
   - cut scope
   - build UI first
   - set up backend first
   - ask for clarification
5. The environment returns consequences:
   - progress
   - blocker
   - social response
   - bug
6. The hidden state updates:
   - stress up if blocker
   - confidence up if progress
   - burnout up if repeated overload
7. The loop continues.

This is how the agent feels human rather than static.

## Branch Simulation Architecture

When simulating multiple strategies for one person:

- every branch gets the same `PersonCore`
- every branch gets the same baseline hidden-state parameters
- every branch gets a different `StrategyOverlay`
- every branch has isolated memory and isolated dynamic state

### Branch equation

```text
BranchReplica =
  PersonCore
+ StateBaselines
+ RelationshipAdapters
+ MemoryGraph copy
+ StrategyOverlay
+ isolated runtime state
+ isolated environment
```

### Important rule

Each branch thinks:

- this is the real path
- this is my real decision
- these are my real consequences

It should not know about sibling branches.

## Exactly What The Strategy Overlay Changes

A strategy overlay is not a new person.

It is a temporary policy bias.

Examples:

- speed-first
- architecture-first
- safe MVP
- experimental overreach

The overlay changes:

- planning horizon
- tolerance for technical debt
- scope-cutting threshold
- help-seeking threshold
- risk appetite during this run
- preferred reward function

Example:

```json
{
  "strategy_name": "speed_first",
  "planning_horizon_multiplier": 0.75,
  "scope_cut_bias": 0.30,
  "technical_debt_tolerance": 0.65,
  "visible_progress_reward": 0.85,
  "risk_acceptance_boost": 0.15
}
```

## Exact Construction Recommendation

### Recommended system modules

1. `Ingestion service`
   Reads chats, timestamps, counterpart labels, work artifacts.
2. `Feature extraction service`
   Computes deterministic linguistic/social/temporal metrics.
3. `Inference service`
   Uses LLMs and heuristics to infer latent human variables.
4. `Profile compiler`
   Produces PersonCore, StateBaselines, RelationshipAdapters, MemoryGraph.
5. `Subconscious State Engine`
   Runs hidden updates every step.
6. `Conscious Workspace Agent`
   Produces first-person plans and language.
7. `Environment engine`
   Simulates task consequences.
8. `Memory updater`
   Records episodic and social consequences.
9. `Branch orchestrator`
   Runs multiple strategy branches.
10. `Evaluator`
   Scores branch outcomes and picks the best.

## What Makes This Closer To A Human

This architecture is stronger than a single-agent design because:

- hidden state exists even when not verbalized
- energy and stress alter reasoning
- work pace can slow under burnout
- empathy can drop under overload
- values remain stable while enactment changes
- the conscious agent only sees felt experience, not raw hidden variables
- memories affect appraisal and action

That is much closer to a human-like system than:

- "pretend to be Navilan"

## What This Is Not

This is still not:

- literal AGI
- consciousness
- a true neural copy
- a provably exact digital twin

It is:

- a layered human-behavior simulator
- with first-person response generation
- hidden state dynamics
- memory
- context sensitivity
- branchable execution

That is the correct scientific framing.

## Recommended MVP

Do not build the full architecture at once.

### MVP version

- one PersonCore
- one hidden state engine
- one conscious agent
- one technical task environment
- three dynamic variables:
  - energy
  - stress
  - confidence
- one slow variable:
  - burnout
- one branch orchestrator with 3 strategies

### Why

This is enough to prove:

- the hidden-layer idea
- first-person realism
- dynamic state effects
- strategy comparison

## Review Readiness Dashboard

- Mathematical analysis layer: Green
- Stable vs dynamic split: Green
- Hidden subconscious-style engine: Green with terminology caution
- Conscious first-person agent: Green
- Branch simulation logic: Green
- Scientific framing: Yellow
- True-human-accuracy claim: Red
- AGI framing: Red

## Final Recommendation

Build the system as:

```text
Replica Compiler
-> PersonCore + MemoryGraph + StateBaselines + RelationshipAdapters
-> Hidden Subconscious State Engine
-> Conscious Workspace Agent
-> Action / Environment Loop
-> Memory Update
-> Branch Orchestrator
-> Outcome Evaluator
```

The best interpretation of your idea is:

**One replicated person, with a hidden internal state engine and a conscious first-person decision layer, running through multiple isolated strategy simulations to discover the best path for that person.**

That is a strong and coherent architecture.

## References

- Dual-process and consciousness review: https://pmc.ncbi.nlm.nih.gov/articles/PMC6084555/
- Global workspace theory overview and conscious access discussion: https://pmc.ncbi.nlm.nih.gov/articles/PMC2771980/
- Conscious processing and global neuronal workspace review: https://pmc.ncbi.nlm.nih.gov/articles/PMC8770991/
- Predictive processing meta-analysis: https://pmc.ncbi.nlm.nih.gov/articles/PMC8355157/
- Interoception and decision-making in frontal cortex: https://pmc.ncbi.nlm.nih.gov/articles/PMC8536360/
- Interoception and motivated action review context: https://pmc.ncbi.nlm.nih.gov/articles/PMC8522807/
- Executive functions: https://pubmed.ncbi.nlm.nih.gov/23020641/
- Emotion regulation review: https://pmc.ncbi.nlm.nih.gov/articles/PMC4979607/
- Self-determination theory and motivation: https://pmc.ncbi.nlm.nih.gov/articles/PMC9088153/
- Burnout and cognitive performance: https://pmc.ncbi.nlm.nih.gov/articles/PMC7926785/
- Sleep and cognition in healthy adults: https://pmc.ncbi.nlm.nih.gov/articles/PMC11045317/
