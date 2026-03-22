# Replica Agent Blueprint

## Purpose

This document describes how to build a high-fidelity `Replica Agent` from chat logs and adjacent signals.

The goal is not a generic chatbot with a copied tone. The goal is a **first-person behavioral simulation** of a specific human that:

- speaks in that person's style
- retrieves memories like that person
- reasons according to that person's values, fears, abilities, and habits
- changes dynamically with stress, fatigue, trust, confidence, and motivation
- can be placed into task simulations or branching scenarios

The technical target is:

```text
Chat logs + work signals + optional interviews
-> extract stable human profile
-> extract dynamic state rules
-> construct first-person Replica Agent
-> run branch simulations
-> compare outcomes with an orchestrator
```

This blueprint is grounded in neuroscience, cognitive psychology, personality science, motivation research, stress research, memory research, and current product landscape review.

## Executive Summary

To build a convincing human replica, the system must model five layers:

1. `Stable core`
   Traits, values, identity themes, relationship style, ability profile, and communication signature.
2. `Memory`
   Episodic memories, semantic self-knowledge, relationship memories, and procedural work habits.
3. `Dynamic state`
   Energy, stress, focus, motivation, confidence, empathy availability, defensiveness, and burnout.
4. `Environment`
   Task difficulty, ambiguity, urgency, social pressure, support, interruptions, time of day, and progress.
5. `Action policy`
   How the person appraises events, chooses actions, updates state, and expresses replies.

The most important scientific constraint is this:

- `Chat logs alone are enough for style, social tendencies, and some trait inference`
- `Chat logs alone are not enough for high-confidence reconstruction of deep values, true technical ability, attachment history, or clinically meaningful inner states`

So the best build uses:

- chat logs for language, interaction, emotional expression, and behavioral patterning
- work artifacts for competence and delivery style
- optional guided interviews/self-report for values, identity, and fears
- ongoing calibration against held-out real responses

## What Makes A Human Human

A human does not reduce to one trait list. The most useful engineering model is:

```text
Human uniqueness
= traits
+ values
+ fears
+ intelligence profile
+ autobiographical memory
+ relationship schemas
+ current physiological/emotional state
+ habits
+ communication style
+ context-sensitive decision policy
```

### The most important persistent human factors

These are the factors that most distinguish one person from another and should persist across conversations and simulations.

1. `Identity narrative`
   The person's self-story, roles, internal labels, and what kind of person they believe they are.
2. `Values hierarchy`
   What they optimize for under tradeoff: truth, harmony, speed, control, autonomy, status, safety, loyalty, craft, ambition.
3. `Fears and insecurities`
   Failure, embarrassment, rejection, loss of control, abandonment, insignificance, conflict, disappointing others.
4. `Trait baselines`
   Emotional stability, conscientiousness, openness, assertiveness, warmth, directness, curiosity, patience, conflict style.
5. `Ability profile`
   Verbal reasoning, systems thinking, working memory capacity, learning rate, emotional intelligence, domain skill, debugging style.
6. `Relationship schema`
   Trust level, attachment/security pattern, status sensitivity, approval sensitivity, reactions to criticism and closeness.
7. `Autobiographical memory`
   What happened to them, what it meant, recurring stories, unresolved wounds, proud moments, identity-shaping experiences.
8. `Communication signature`
   Word choice, pacing, bluntness, humor, punctuation, hedging, message length, favorite phrases, emotional expressiveness.
9. `Work behavior`
   Bias toward speed or quality, help-seeking behavior, scope control, overengineering tendency, persistence, shutdown patterns.
10. `Emotion regulation style`
   How quickly emotions rise, how long they last, and how the person regulates or fails to regulate them.

### The most important dynamic human factors

These fluctuate and change behavior from moment to moment.

1. `Energy`
2. `Stress / arousal`
3. `Mood`
4. `Emotional intensity`
5. `Focus`
6. `Working memory load`
7. `Confidence / self-efficacy`
8. `Motivation intensity`
9. `Trust / safety`
10. `Defensiveness`
11. `Empathy availability`
12. `Burnout / morale`

## Scientific Basis

This blueprint is guided by a layered scientific picture:

- `Executive control` matters because inhibition, working memory, and cognitive flexibility shape reasoning quality.
- `Emotion regulation` matters because emotions do not just color language; they alter appraisal, decision-making, and social response.
- `Motivation` matters because autonomy, competence, and relatedness strongly affect effort and persistence.
- `Autobiographical memory` matters because personal identity and future simulation depend on remembered self-relevant events.
- `Sleep / energy / stress` matter because they directly alter working memory, inhibition, attention, pace, and error rates.
- `Burnout` matters because chronic exhaustion changes initiative, cynicism, and efficacy over time.
- `Social cognition` matters because humans do not decide in a vacuum; trust, fairness, and relationship meaning change action selection.

### What we should not overclaim

- We cannot infer a perfect "mind copy" from chats.
- We cannot infer clinical diagnosis from ordinary logs.
- We cannot infer trauma, attachment history, or hidden beliefs with high confidence without direct evidence.
- We can build a `behaviorally plausible first-person simulation`, not a literal digital consciousness.

## What Data We Need

### Minimum viable data

1. `Chat logs`
   The primary source for style, interaction patterns, expressed emotion, topic preference, and behavioral tendencies.
2. `Metadata`
   Timestamps, recipient, thread, channel, and response timing.
3. `Context labels`
   Friend, coworker, manager, customer, romantic, public, private, urgent, routine.

### Strongly recommended data

4. `Work artifacts`
   Commits, PR comments, tickets, docs, issue threads, and meeting notes.
5. `Outcome signals`
   Which tasks were completed, abandoned, delayed, escalated, or redone.
6. `Human interview / self-report`
   Core values, fears, top goals, burnout triggers, proud moments, and "what people misunderstand about me."

### Nice-to-have data

7. `Calendar / schedule data`
   Helps infer workload, fatigue windows, and interruptions.
8. `Relationship graph`
   Repeated interlocutors and their social role.
9. `User feedback loop`
   "This sounds like me" / "This is too cold" / "I would never say this."

## What To Extract From Chat Logs

The extraction pipeline should separate `observable features` from `inferred latent variables`.

### A. Observable linguistic features

- message length distribution
- sentence complexity
- vocabulary diversity
- punctuation habits
- emoji frequency
- capitalization style
- slang / jargon density
- filler words
- profanity rate
- question frequency
- exclamation / emphasis rate
- hedging words: maybe, probably, I think
- certainty words: definitely, clearly, obviously
- modal verbs: should, must, can, need to
- first-person / second-person pronoun use

### B. Observable conversational features

- response latency
- turn-taking style
- interruption tendency
- repair behavior
- answer completeness
- follow-up question rate
- advice-giving frequency
- reassurance behavior
- conflict initiation / de-escalation rate
- apology rate
- gratitude rate
- message burstiness

### C. Observable emotional-expression features

- average sentiment / valence
- emotional range
- volatility
- frustration markers
- warmth markers
- supportiveness markers
- self-disclosure rate
- empathy phrases
- contempt / dismissal markers
- emotional suppression markers

### D. Observable topic and knowledge features

- frequent topics
- domain-specific concepts
- technical stack familiarity
- recurring goals
- recurring complaints
- recurring stories
- recurring identity claims
- preferences / dislikes

### E. Inferred latent variables

These must be inferred probabilistically, not asserted as facts.

- warmth
- directness
- assertiveness
- empathy
- patience
- curiosity
- risk tolerance
- conflict avoidance
- emotional openness
- optimism / pessimism
- perfectionism
- approval sensitivity
- autonomy need
- competence need
- relatedness need
- shame sensitivity
- perceived control need
- identity themes
- fear profile
- stress triggers
- motivational profile

## Human Model: What Changes And What Stays Stable

The most important engineering decision is to divide the person into time-scale layers.

### Layer 1: Stable core

These should change slowly, if at all, unless the system has strong longitudinal evidence.

- trait baselines
- values hierarchy
- identity themes
- fear / insecurity structure
- attachment / trust style baseline
- ability profile
- communication signature
- long-term goals
- recurrent self-beliefs

### Layer 2: Slow-changing state

These can change over days or weeks.

- morale
- self-efficacy
- relationship trust by person
- project confidence
- habit strength
- chronic stress load
- burnout
- perceived career momentum

### Layer 3: Fast-changing state

These can change minute to minute or hour to hour.

- energy
- mood
- emotional intensity
- stress
- focus
- working memory load
- confidence
- defensiveness
- empathy availability
- motivation intensity

### Scientific note

`Core values should not flip quickly.`

What changes quickly is the person's ability to **enact** those values.

Example:

- low energy does not instantly erase conscientiousness
- low energy can reduce follow-through, patience, and cognitive control
- the person may behave "less conscientious" even if the trait is still present

So implementation should distinguish:

- `trait baseline`
- `state-modulated behavior`

## Suggested Internal Schema

```json
{
  "person_core": {
    "identity_narrative": [],
    "trait_vector": {},
    "value_weights": {},
    "fear_vector": {},
    "ability_profile": {},
    "relationship_baselines": {},
    "style_signature": {},
    "work_style": {}
  },
  "person_state": {
    "energy": 0.72,
    "stress": 0.31,
    "mood_valence": 0.10,
    "emotion_intensity": 0.28,
    "focus": 0.64,
    "working_memory_load": 0.35,
    "confidence": 0.58,
    "motivation": 0.66,
    "defensiveness": 0.18,
    "empathy_available": 0.61,
    "burnout": 0.14,
    "morale": 0.62
  },
  "memory": {
    "episodic": [],
    "semantic_self": [],
    "social": [],
    "procedural": []
  },
  "runtime_context": {
    "channel": "work_chat",
    "recipient_role": "peer",
    "time_of_day": "late_evening",
    "task_pressure": 0.71,
    "ambiguity": 0.52,
    "support": 0.30
  }
}
```

## Mathematical Extraction From Chat Logs

### Step 1: Build raw feature vectors

For every message, thread, and counterpart, compute:

#### Linguistic features

- token_count
- type_token_ratio
- average_sentence_length
- punctuation_rate
- emoji_rate
- hedging_rate
- certainty_rate
- profanity_rate
- first_person_rate
- second_person_rate
- question_rate
- apology_rate
- gratitude_rate

#### Temporal features

- median_response_latency
- time-of-day activity histogram
- weekday/weekend pattern
- burst_length
- recovery-after-conflict latency

#### Social features

- reciprocity score
- interruption score
- mirroring score
- warmth score
- disagreement score
- repair score
- supportiveness score

#### Emotional features

- valence mean
- valence variance
- arousal proxy
- frustration frequency
- anxiety markers
- anger markers
- self-disclosure rate

#### Topic/knowledge features

- topic embeddings
- domain keyword density
- product/engineering vocabulary
- planning vs execution vocabulary
- uncertainty vocabulary

### Step 2: Normalize by context

Humans talk differently with:

- friends
- authority
- direct reports
- customers
- strangers
- public posts

So compute both:

- `global features`
- `context-specific features`

Example:

```text
directness_global = 0.71
directness_with_manager = 0.48
directness_with_peers = 0.77
directness_with_close_friends = 0.82
```

### Step 3: Infer latent variables

Latent variables should be estimated using multiple signals, not one prompt.

Example:

```text
assertiveness_score =
  0.25 * direct_language_rate
+ 0.20 * disagreement_rate
+ 0.15 * request_clarity
+ 0.10 * interruption_score
+ 0.15 * self-advocacy markers
+ 0.15 * model_inference
```

```text
warmth_score =
  0.20 * gratitude_rate
+ 0.20 * supportive_language_rate
+ 0.15 * relational_check_in_rate
+ 0.10 * positive_affect_markers
+ 0.10 * mirroring_score
+ 0.25 * model_inference
```

The exact weights should be learned later, but the system should start with transparent heuristics.

### Step 4: Separate observed from inferred confidence

Every field should carry confidence:

```json
{
  "risk_tolerance": {
    "value": 0.62,
    "confidence": 0.44,
    "source_mix": {
      "observed": 0.30,
      "inferred": 0.70
    }
  }
}
```

This prevents overclaiming.

## First-Person Replica Construction

The replica must behave as the person from the inside.

That means:

- it should not narrate the person from the third person
- it should not say "Navilan would probably..."
- it should use first-person autobiographical memory and goals
- it should experience the current state as its own condition

### Correct architecture

```text
Operator Layer (hidden)
  - data ingestion
  - trait inference
  - state updates
  - memory retrieval
  - evaluation

Replica Layer (visible to the agent)
  - first-person self-model
  - retrieved memories written as self memories
  - current emotional/resource state
  - current task and environment
  - no mention that it is a simulation
```

### Example runtime prompt shape

```text
You are responding as yourself.

Current self-model:
- You care a lot about speed and visible progress.
- You become impatient when blocked by avoidable ambiguity.
- You prefer direct answers and actionable plans.
- You feel more confident after tangible progress.

Current state:
- energy: low-moderate
- stress: rising
- confidence: slightly dented
- motivation: still high
- empathy availability: reduced because cognitive load is high

Relevant memories:
- I have been burned before by overengineering early.
- I get momentum from shipping something visible quickly.
- I dislike vague back-and-forth when time is tight.

Task:
- build the first version of the PDF summarizer under time pressure.

Respond exactly as you would in this situation.
```

## Dynamic Human State Engine

This is the part that makes the agent feel alive instead of static.

### Core dynamic variables

#### Resource state

- energy
- sleep debt
- fatigue
- focus
- working memory load

#### Emotional state

- mood valence
- emotional intensity
- stress/arousal
- frustration
- anxiety
- defensiveness

#### Motivational state

- motivation intensity
- perceived autonomy
- perceived competence
- perceived relatedness/support
- confidence/self-efficacy

#### Social state

- trust
- empathy availability
- threat perception
- status sensitivity activation

#### Long-burn state

- burnout
- morale
- cynicism distance
- reduced efficacy

### Update equations

These are not intended as final scientific truth. They are practical simulation equations.

#### Threat appraisal

```text
threat_t =
  sigmoid(
    a1 * goal_conflict
  + a2 * status_risk
  + a3 * uncertainty
  + a4 * social_rejection_risk
  + a5 * past_failure_activation
  - a6 * perceived_control
  - a7 * support
  )
```

#### Energy update

```text
energy_t+1 =
  clamp(
    energy_t
  + sleep_recovery
  + break_recovery
  + progress_reward
  - effort_cost
  - context_switch_cost
  - stress_cost
  + circadian_bonus(time_of_day)
  )
```

#### Stress update

```text
stress_t+1 =
  clamp(
    stress_t
  + blocker_pressure
  + deadline_pressure
  + uncertainty
  + social_conflict
  - progress_relief
  - support_buffer
  - regulation_effect
  )
```

#### Motivation update

Using self-determination principles:

```text
motivation_t+1 =
  clamp(
    motivation_t
  + b1 * autonomy_satisfaction
  + b2 * competence_satisfaction
  + b3 * relatedness_satisfaction
  + b4 * meaning_alignment
  - b5 * coercion
  - b6 * repeated_failure
  )
```

#### Confidence / self-efficacy update

```text
confidence_t+1 =
  clamp(
    confidence_t
  + success_signal
  + past_mastery_retrieval
  - repeated_error_signal
  - social_criticism_cost
  )
```

#### Burnout update

```text
burnout_t+1 =
  clamp(
    burnout_t
  + c1 * chronic_stress
  + c2 * low_control
  + c3 * sleep_debt
  + c4 * value_conflict
  + c5 * overload_duration
  - c6 * recovery
  - c7 * support
  - c8 * meaningful_progress
  )
```

#### Executive control / reasoning depth

```text
reasoning_depth_t =
  base_reasoning_depth
  * (1 - d1 * stress_t)
  * (1 - d2 * fatigue_t)
  * (1 - d3 * working_memory_load_t)
  * (1 + d4 * confidence_t)
```

#### Empathy availability

```text
empathy_available_t =
  empathy_trait
  * trust_t
  * regulation_capacity
  * (1 - ego_depletion_t)
  * (1 - acute_threat_t)
```

### Behavioral consequences

These state variables must affect outputs.

#### Examples

- lower energy -> slower pace, shorter replies, lower patience, more heuristic decisions
- higher stress -> more rigid thinking, worse inhibition, higher error rate
- low confidence -> more reassurance-seeking, less decisive planning
- high burnout -> lower initiative, more cynicism, easier task pruning, lower willingness to explore
- low empathy availability -> colder tone, less perspective-taking, more bluntness under load
- low perceived control -> faster demoralization under blockers

## Memory System

To feel like a person, the agent needs memory at several levels.

### 1. Episodic memory

Self-relevant events:

- arguments
- failures
- successes
- turning points
- emotionally salient moments

Fields:

- what happened
- who was involved
- how it felt
- what meaning it acquired
- how strongly it changed self-belief

### 2. Semantic self-memory

Stable facts:

- my role
- what I believe I am good at
- what I dislike
- what I usually do under pressure
- what kind of people I trust

### 3. Social memory

Per-person edges:

- trust
- affection
- respect
- fear
- resentment
- obligation
- safety

### 4. Procedural memory

Habit loops and work routines:

- how I debug
- how I scope projects
- how I recover from blockers
- how I ask for help

## Technical Ability Model

For workplace and product simulations, the agent must have a skill map.

### Example ability profile

- verbal reasoning
- systems thinking
- abstraction ability
- learning speed
- working memory capacity
- planning depth
- execution speed
- attention to detail
- debugging skill
- product sense
- communication skill
- emotional intelligence

### Domain skill map

- frontend
- backend
- design
- data
- DevOps
- documentation
- stakeholder management
- research
- writing
- delegation

### Work-style overlays

- speed-first vs quality-first
- exploratory vs structured
- asks for help early vs late
- overengineers vs cuts scope
- prefers visible wins vs foundational work

## Full Construction Pipeline

```text
1. Ingest logs and metadata
2. Clean / segment by speaker, context, and relationship
3. Extract raw linguistic, social, emotional, temporal, and topic features
4. Infer latent human variables with confidence scores
5. Build PersonCore
6. Build MemoryGraph
7. Learn context adapters by relationship/channel
8. Initialize PersonState baselines
9. Build first-person runtime representation
10. Run held-out validation
11. Calibrate with human feedback
12. Deploy into simulations
```

### Recommended model architecture

#### System A: Feature engine

- deterministic extractors
- embeddings
- social graph builder
- topic clustering
- style fingerprinting

#### System B: Inference engine

- LLM for values/fears/identity summaries
- probabilistic trait estimator
- confidence tagging

#### System C: Memory engine

- vector store
- graph store for people/events
- salience and recency scoring

#### System D: State engine

- numeric simulation of resource, emotion, and motivation states

#### System E: Response engine

- first-person LLM generation from:
  - PersonCore
  - current PersonState
  - retrieved memories
  - current context

#### System F: Consistency critic

- checks:
  - would this person say this?
  - does this violate values?
  - does tone match state?
  - is the knowledge consistent?

## What Chat Logs Can And Cannot Reliably Recover

### High-confidence from logs

- tone and style
- directness / hedging
- verbosity
- pacing patterns
- social warmth markers
- conflict style
- emotional expression patterns
- frequently discussed topics
- some stable preferences
- role-specific behavior

### Medium-confidence from logs

- empathy style
- curiosity
- assertiveness
- need for control
- approval sensitivity
- work style tendencies
- optimism / pessimism
- confidence expression style

### Low-confidence from logs alone

- deep values hierarchy
- true technical ability
- inner fears not verbally expressed
- trauma history
- attachment structure
- real emotional baseline outside the observed context
- intelligence in unobserved domains

### Conclusion

If the goal is high accuracy, do not rely only on chat logs.

Use:

- chat logs
- work artifacts
- explicit questionnaires or interview mode
- feedback calibration

## Validation: How We Know The Replica Is Good

### Offline evaluation

Hold out part of the real logs and ask the replica to respond to those prompts.

Measure:

- style similarity
- semantic similarity
- decision similarity
- emotional consistency
- relationship-specific behavior consistency

### Human evaluation

Use:

- self-rating by the source person
- rating by close peers
- blinded judges comparing real vs simulated replies

Questions:

- Does this sound like them?
- Does this reason like them?
- Does this handle stress like them?
- Would they actually choose this?

### Task simulation evaluation

Give the real person and the replica similar task scenarios.

Compare:

- plan shape
- time estimates
- scope choices
- quality thresholds
- escalation behavior
- reaction to blockers

### Ongoing calibration

Every disagreement should update:

- confidence tags
- context adapters
- value weights
- state-transition parameters

## Safety, Consent, And Product Risks

This project has serious ethical and legal implications.

### Required guardrails

- explicit consent from the source person
- clear permission scope for use cases
- delete/export rights
- audit log for every generation
- watermark or metadata indicating the output is simulated
- no hidden impersonation
- restricted use for sensitive domains unless the source opts in

### Risks

- false confidence in a "digital twin"
- privacy violations from chat ingestion
- emotional manipulation
- employment / reputational misuse
- overfitting to one context
- identity drift over time

### Product language recommendation

Avoid:

- "perfect human clone"
- "conscious copy"
- "exact digital twin"

Prefer:

- "behaviorally grounded first-person replica"
- "task-specific decision simulation"
- "high-fidelity persona model"

## Market Research And Product Landscape

### Current product categories

#### 1. AI companions

Examples:

- Replika positions itself as an AI companion with memory, emotional support, and ongoing relationship interaction.

What they do well:

- emotional continuity
- persistent conversation
- relationship-like interaction

What they generally do not do:

- high-confidence first-person modeling from a real person's chat corpus
- dynamic task simulation with branch comparison
- rigorous state modeling for burnout, executive control, and work behavior

#### 2. Character / persona creators

Examples:

- Character.AI provides user-created personalities and characters for interactive conversation.

What they do well:

- personality scaffolding
- roleplay
- conversational engagement

Gap:

- generally weak grounding in a real person's observed behavior
- weak causal task simulation

#### 3. Digital mind / expertise clone tools

Examples:

- Delphi focuses on turning a person's content into an interactive digital self in their voice.

What they do well:

- knowledge capture
- tone mirroring
- creator/expert interaction at scale

Gap:

- less emphasis on dynamic internal state simulation
- less emphasis on branch execution and task strategy evaluation

#### 4. Persona + multimodal avatar systems

Examples:

- Tavus offers personas, objectives, guardrails, and real-time multimodal conversational experiences.

What they do well:

- face-to-face interaction
- multimodal realism
- app integration

Gap:

- not primarily positioned around first-person replica simulation for work/task strategy evaluation

### Market gap

The clear gap is:

```text
Real-person grounding
+ dynamic human state modeling
+ first-person task execution simulation
+ multi-branch strategy comparison
```

Most existing products optimize for:

- companionship
- entertainment
- creator access
- customer interaction

Your proposed product is different:

- build a replica from real signals
- run that replica through realistic task simulations
- compare branches and recommend the best strategy for that person

That is a stronger moat than "chat with an AI version of me."

### Best early use cases

1. `Technical execution planning`
   Which strategy is most likely to help this engineer/founder ship successfully?
2. `Difficult conversation rehearsal`
   How is this person likely to react to a message or decision?
3. `Team-fit planning`
   Which person is best suited for this task, under this deadline and pressure profile?
4. `Burnout-aware workflow design`
   Which plan gets the output without driving the person into overload?

## Recommended MVP

Do not build the full human model all at once.

### MVP scope

Build:

- first-person replica from chat logs
- stable core profile
- small dynamic state model
- relationship-aware responses
- one technical task simulation
- three strategy branches
- orchestrator scoring

### MVP dynamic variables

- energy
- stress
- confidence
- motivation
- focus
- burnout

### MVP core variables

- directness
- warmth
- assertiveness
- curiosity
- conflict avoidance
- risk tolerance
- conscientiousness proxy
- values hierarchy
- work style
- communication signature

### MVP success criteria

- the source person says "this feels like me"
- close peers recognize the style
- the agent reacts plausibly to blockers
- branch outputs differ in human-believable ways
- orchestrator recommendation is actionable

## Final Build Recommendation

If the goal is a high-accuracy replica agent, the best technical strategy is:

```text
Use chat logs to model voice, social behavior, and expressed patterns.
Use work artifacts to model competence and execution style.
Use interview/self-report to calibrate values, fears, and identity.
Use a numeric state engine for energy, stress, motivation, and burnout.
Use an LLM only as the final first-person reasoning/rendering layer.
Validate on held-out conversations and task choices.
```

The system should be framed as:

**A first-person, behaviorally grounded replica agent that simulates how a real person is likely to think, speak, and act under changing conditions.**

## References

### Primary / research sources

- Diamond, A. `Executive Functions.` PubMed: https://pubmed.ncbi.nlm.nih.gov/23020641/
- Gross et al. `Emotion regulation involves both model-based and model-free processes.` Nature Reviews Neuroscience: https://www.nature.com/articles/nrn.2016.79
- McRae & Gross review path via PMC: https://pmc.ncbi.nlm.nih.gov/articles/PMC4979607/
- Self-Determination Theory and work motivation review: https://pmc.ncbi.nlm.nih.gov/articles/PMC9088153/
- Self-Determination Theory workplace meta-analysis: https://pmc.ncbi.nlm.nih.gov/articles/PMC12887546/
- Burnout and cognitive performance: https://pmc.ncbi.nlm.nih.gov/articles/PMC7926785/
- Burnout evidence review: https://pmc.ncbi.nlm.nih.gov/articles/PMC10630726/
- Autobiographical memory meta-review: https://pmc.ncbi.nlm.nih.gov/articles/PMC12110366/
- Supporting the self-concept with memory: https://pmc.ncbi.nlm.nih.gov/articles/PMC4666106/
- Social cognition in decision making: https://pmc.ncbi.nlm.nih.gov/articles/PMC2581783/
- Sleep and cognition in healthy adults: https://pmc.ncbi.nlm.nih.gov/articles/PMC11045317/
- Allostatic load and cumulative biological risk: https://pmc.ncbi.nlm.nih.gov/articles/PMC4163075/
- Energetic model of allostatic load: https://pmc.ncbi.nlm.nih.gov/articles/PMC10082134/
- Personality development / stability overview: https://pmc.ncbi.nlm.nih.gov/articles/PMC10142293/
- Adult attachment, stress, and romantic relationships: https://pmc.ncbi.nlm.nih.gov/articles/PMC4845754/
- Adult attachment and physical health: https://pmc.ncbi.nlm.nih.gov/articles/PMC6191372/
- Ability emotional intelligence and working memory: https://pmc.ncbi.nlm.nih.gov/articles/PMC5600979/
- Neural bases of emotional intelligence competencies: https://pmc.ncbi.nlm.nih.gov/articles/PMC2799712/

### Product / market landscape sources

- Replika official site: https://replika.com/
- Replika help center overview: https://help.replika.com/hc/en-us/articles/115001070951-What-is-Replika-
- Character.AI official character creation guide: https://support.character.ai/hc/en-us/articles/15064123230747-Character-Creation-Guide
- Character.AI official mobile app launch overview: https://blog.character.ai/character-ai-launches-mobile-app-for-ios-and-android/
- Delphi official site: https://www.delphi.ai/
- Delphi docs onboarding: https://docs.delphi.ai/onboarding
- Delphi interview mode: https://www.delphi.ai/blog/interview-mode
- Tavus conversational AI video: https://www.tavus.io/conversational-ai-video
- Tavus Persona Builder: https://www.tavus.io/lp/persona-builder
