# PreCog Hackathon Deck

This is a slide-by-slide presentation outline for the current product, written to stay technically accurate to what is actually built today while still sounding ambitious and competitive.

The first section is strictly about the working prototype.
The final section is explicitly labeled as vision.

---

## 0. One-line pitch

**PreCog is an AI decision simulator for high-stakes team execution: it analyzes who should own a task, simulates how different people would approach it, and returns the best execution playbook before the team commits real time and money.**

---

## 1. Recommended 3-minute deck structure

Use **7 main slides**.
Keep the presentation tight, visual, and fast.

### Timing

- Slide 1: 0:20
- Slide 2: 0:25
- Slide 3: 0:25
- Slide 4: 0:35
- Slide 5: 0:30
- Slide 6: 0:30
- Slide 7: 0:15

Total: about 3:00

---

# Main Deck

## Slide 1: The Problem

### Title
**Teams choose owners and plans with vibes, not evidence**

### On-slide text

**When a team gets an urgent task, two decisions matter immediately:**

- Who should lead it?
- What execution path is most likely to work?

**Today, teams guess.**

- They over-trust confidence
- They ignore burnout and collaboration risk
- They commit to a plan before testing alternate futures

**Result:** wasted hours, wrong owner, wrong plan, preventable failure

### Visual

A clean split-screen:

- Left: chaotic team chat / sticky notes / “Who should own this?” / “We have 8 hours”
- Right: a branch diagram with failure paths highlighted in red

Or a single bold visual:

- urgent task card in the center
- arrows pointing to 4 candidate owners
- each path fades into uncertainty

### Speaker notes

“Real teams do not just need answers. They need the right owner, the right plan, and the right collaboration structure under time pressure. Right now that decision is mostly intuition.”

---

## Slide 2: The Solution

### Title
**PreCog picks the best owner before execution starts**

### On-slide text

**PreCog turns people or agents into execution replicas, then runs branch simulations before the team commits.**

It does 3 things:

1. Builds first-person agent profiles from dossiers or chat logs
2. Ranks who is the best fit for a task
3. Simulates multiple execution branches and outputs the best playbook

**Output:**

- best owner
- collaboration recommendation
- likely failure modes
- concrete step-by-step plan

### Visual

A 3-step pipeline:

`People Context -> Fit Ranking -> Branch Simulation -> Execution Playbook`

Below it, add a small screenshot of the real UI:

- ranking table
- branch explorer
- playbook panel

### Speaker notes

“We are not building another generic chatbot. We are building a workflow system that helps a team decide who should execute, how they should execute, and what could go wrong before they start.”

---

## Slide 3: What We Built

### Title
**Working prototype: dossier-native + chat-log-native orchestration**

### On-slide text

**What works today**

- FastAPI backend for compilation, ranking, simulation, and orchestration
- React UI for running the workflow live
- Dossier compiler for `persons/`
- Corpus compiler for chat logs
- Optional RocketRide enrichment on the chat-log path
- Gemini-backed reasoning
- Hermes-backed agentic planning
- Isolated branch workspaces with trace artifacts

**This is a real end-to-end system, not a mockup.**

### Visual

A product architecture card layout:

- `Frontend`
- `Orchestrator API`
- `Replica Compiler`
- `Branch Simulator`
- `Execution Playbook`

Make the “working prototype” label visually prominent.

### Speaker notes

“The key thing here is that this is not slideware. We have a working frontend, backend, ranking system, branch simulator, and artifact trail.”

---

## Slide 4: Demo Scenario

### Title
**Example: “We need a websocket loop and same-day outreach in 8 hours”**

### On-slide text

**Input**

“Who should lead this task, who should support, and what execution path is most likely to succeed?”

**PreCog returns**

- ranked candidates
- personal analysis for each candidate
- collaboration plan
- multi-branch sandbox simulations
- winning execution playbook

**Why this matters**

- urgent startup teams
- hackathon teams
- small companies with uneven strengths
- any team where execution risk is human, not just technical

### Visual

Use a screenshot or mock of the current UI with 4 blocks visible:

- ranking table
- candidate analysis
- collaboration plan
- branch explorer

If you demo live, this slide should mirror the screen you’re about to show.

### Speaker notes

“Instead of asking ‘what should we do,’ we ask a more useful question: ‘who should do this, with whom, and through which path?’ That is what the product solves.”

---

## Slide 5: Why AI Is Core, Not Cosmetic

### Title
**AI is the engine of the workflow, not a wrapper around it**

### On-slide text

**AI is used in 4 places:**

1. Building structured person context from unstructured inputs
2. Scoring task-person fit across multiple dimensions
3. Generating and evaluating branch actions in sandboxed simulations
4. Reversing the best branch into an actionable playbook

**Without AI, this collapses back into manual intuition.**

### Visual

A layered diagram:

- `Context Construction`
- `Fit Scoring`
- `Simulation`
- `Playbook Synthesis`

Each layer should show that AI is a decision component, not just a chat surface.

### Speaker notes

“AI is doing the hard part here: interpreting human context, simulating alternate execution paths, and turning that into operational advice. It’s not answering trivia; it’s changing how a team chooses and executes work.”

---

## Slide 6: Technical Architecture

### Title
**How we built it**

### On-slide text

**System design**

- FastAPI orchestration backend
- React + Vite frontend
- Replica packages with memory, identity, state, and runtime policy
- Branch-local sandbox workspaces
- Persisted traces, artifacts, and playbooks

**AI stack**

- **Gemini API** for backend reasoning and reflection
- **Hermes on Codex** for agentic planning and branch proposals
- **RocketRide** on the corpus path to convert chat logs into structured person context

### Visual

Use a left-to-right technical flow:

`Chat logs / dossiers`
-> `Compiler`
-> `Replica package`
-> `Ranking`
-> `Branch simulator`
-> `Playbook`
-> `UI`

Then add 3 highlighted badges:

- `Gemini`
- `Hermes`
- `RocketRide`

### Speaker notes

“Gemini powers the reasoning layer. Hermes handles the live agentic planning path. RocketRide is integrated on the chat-log ingestion path, where it enriches raw communication into structured people context that we then compile into deployable agents.”

### Important accuracy note for speaking

Say this exactly if asked:

“RocketRide is currently integrated on the corpus ingestion path only. It is used to turn chat-log input into structured people context. The runtime and branch orchestration stay inside PreCog.”

Do **not** say RocketRide runs the whole agent runtime.

---

## Slide 7: Why This Can Win

### Title
**Real problem. Real system. Clear next step.**

### On-slide text

**Impact**

- helps teams avoid wrong-owner, wrong-plan failures

**Innovation**

- combines human-fit ranking with branch simulation

**Execution**

- working full-stack prototype with real orchestration

**AI**

- AI is central to the system’s value, not an add-on

**Pitch**

PreCog helps teams simulate execution before they pay for mistakes in the real world.

### Visual

A final hero screen:

- product screenshot in device frame
- one bold sentence underneath:
  `Simulate the team before the team commits`

### Speaker notes

“PreCog is useful immediately for founders, student teams, operators, and fast-moving small teams. We think this is the beginning of execution intelligence, not just task assistance.”

---

# Vision Section

This should be clearly labeled as vision, roadmap, or future direction so it does not blur with the working prototype.

## Slide 8: Vision

### Title
**Vision: a predictive execution engine for humans and agents**

### On-slide text

**What we want to build next**

- richer person models from long-term communication history
- team-combination search, not just single-owner selection
- deeper multi-agent simulation across parallel branches
- external-world simulators for users, markets, deadlines, and teammates
- execution monitoring after the decision is made
- feedback loops that learn which simulated branches actually matched reality

**Long-term vision**

PreCog becomes the layer that predicts how a team will execute before the team spends real money, reputation, and time.

### Visual

A bigger systems map:

- `People`
- `Agents`
- `Tasks`
- `Markets`
- `Execution branches`
- `Outcome feedback`

All connected into one intelligence loop.

### Speaker notes

“Today PreCog helps you choose the best owner and the best path. The bigger vision is a predictive layer for execution itself: before a team builds, hires, launches, or pivots, they simulate likely futures and choose the strongest one.”

---

# Demo Script

Use this for the live 35 to 45 second demo.

## Demo flow

1. Show the prompt box with an urgent execution task
2. Run the orchestration
3. Point at the ranking table
4. Point at candidate analysis
5. Open one branch
6. Show the final playbook

## Demo narration

“Here we give PreCog an urgent team task. It ranks who should lead, explains why, recommends how collaboration should work, simulates multiple execution branches, and finally gives us the best playbook to run in real life.”

If you have time:

“Notice that it’s not just choosing the strongest technical person. It is balancing fit, urgency, stamina, outreach, and failure risk.”

---

# Exact Judge-Friendly Framing

If you want one polished 60-second narrative, use this:

“PreCog solves a real team problem: when an urgent task shows up, most teams guess who should own it and guess how to execute it. That leads to wrong owners, burnout, bad collaboration, and wasted time. We built a system that compiles people into structured execution replicas, ranks who is best suited for a task, simulates multiple execution branches, and returns the best playbook before the team commits. Our prototype is full-stack: React frontend, FastAPI backend, Gemini-powered reasoning, Hermes-backed planning, and RocketRide integrated on the chat-log ingestion path to transform raw communication into structured people context. The result is a practical AI workflow for better execution decisions, not just better chat.”

---

# Suggested Visual Style

## Overall look

- Minimal, sharp, technical
- Dark text on light background or muted dark mode, but stay clean
- Avoid generic AI gradients and stock robot imagery
- Use system diagrams, branch trees, and product screenshots

## Colors

- Deep navy or charcoal
- Off-white or warm gray background
- Accent color in electric blue or vivid orange
- Use red sparingly only for failure branches

## Typography

- Bold sans serif for titles
- Monospace for architecture labels and prompts

## Visual language

- Branch trees
- ranking tables
- sandbox cards
- artifact snapshots
- pipeline diagrams

This should feel like an execution system, not a therapy app or AI assistant wrapper.

---

# What Not To Claim

Do not say:

- “RocketRide runs the entire system”
- “We have production customer usage” unless you do
- “We trained a custom model” unless you did
- “We deployed real external actions” because the branch environment is simulated
- “The repo contains the people data” because it does not

Safe phrasing:

- “working prototype”
- “real orchestration flow”
- “simulated external environment”
- “optional RocketRide enrichment on the corpus path”
- “local dossier data at runtime”

---

# Backup / Q&A Slides

If you want extra slides after the main 3-minute deck, add these as appendix only.

## Backup Slide A: Ranking Dimensions

Title:
**How PreCog chooses the best owner**

Include:

- technical fit
- urgency fit
- communication / outreach fit
- ambiguity tolerance
- persistence / stamina fit
- collaboration fit
- pressure failure risk

## Backup Slide B: Sandbox Branching

Title:
**How the simulation works**

Include:

- isolated branch workspace
- step-by-step action attempts
- simulated environment response
- hidden state drift
- artifact ledger
- branch scoring

## Backup Slide C: Data Safety

Title:
**Private by default**

Include:

- local dossier and corpus inputs
- code-only public repo
- local runtime artifacts excluded from git

## Backup Slide D: RocketRide + Gemini

Title:
**How RocketRide and Gemini fit into the stack**

Include:

- RocketRide transforms chat logs into structured person context
- Gemini powers backend reasoning and reflection
- Hermes drives agentic planning
- PreCog owns ranking, branching, and playbook synthesis

---

# Final recommendation

If you only have time for one message to the judges, make it this:

**PreCog helps teams simulate execution before they commit to it.**
