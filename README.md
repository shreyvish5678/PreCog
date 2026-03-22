# PreCog

PreCog is a dossier-native and corpus-native replica orchestrator.

It now includes:

- a FastAPI backend for corpus compilation, dossier compilation, ranking, orchestration, simulation, and evaluation
- a React + Vite frontend with a landing page and live demo flow
- Hermes-on-Codex as the main agentic planning backend
- Gemini as the default backend reasoning provider
- an optional RocketRide adapter on the chat-log ingestion path only

## Repo Layout

- `backend/`: API, compiler, runtime, orchestrator, providers
- `frontend/`: landing page and demo UI
- `tests/`: focused regression and system tests

This public repo is code-only. Local chat logs, dossier data, sample corpora, and reference clones are intentionally not committed.

## Install

### Python

```bash
cd /Users/shreyvishen/ProCog/code
python3 -m pip install -e .
```

### Frontend

```bash
cd /Users/shreyvishen/ProCog/code/frontend
npm install
```

## Environment

Gemini powers the default backend reflection/runtime path:

```bash
export GEMINI_API_KEY="your-gemini-key"
export GEMINI_MODEL="gemini-3-flash-preview"
```

Hermes is used for the live agentic planning path when available. RocketRide is optional and only needed if you want chat-log enrichment during corpus compilation.

```bash
export ROCKETRIDE_URI="https://your-engine.example.com"
export ROCKETRIDE_APIKEY="your-api-key"
```

## Run

### Backend

```bash
cd /Users/shreyvishen/ProCog/code
python3 -m uvicorn backend.main:app --host 127.0.0.1 --port 8000 --reload
```

### Frontend Dev

```bash
cd /Users/shreyvishen/ProCog/code/frontend
npm run dev
```

The frontend dev server proxies `/api` to `http://127.0.0.1:8000`.

### Frontend Build

```bash
cd /Users/shreyvishen/ProCog/code/frontend
npm run build
```

After a build, the backend serves the frontend at:

- `http://127.0.0.1:8000/`
- `http://127.0.0.1:8000/demo`

## Main Workflows

### Dossier Workflow With `persons/`

The checked-in repo does not include your private `persons/` directory. Add your own local dossier folder at runtime.

Compile dossier agents:

```bash
cd /Users/shreyvishen/ProCog/code
python3 -m backend.cli compile-dossiers --root-path persons
```

Rank all dossier candidates for a task:

```bash
python3 -m backend.cli rank-task \
  --root-path persons \
  --task "We need to build a websocket loop, stabilize a demo, and line up same-day outreach in 8 hours."
```

Run the full orchestration:

```bash
python3 -m backend.cli orchestrate \
  --root-path persons \
  --relationship peer \
  --max-branches 3 \
  --max-steps 3 \
  --task "We have one day to decide who among Shrey, Navilan, Amrith, and Nilesh should lead a websocket-driven product sprint, who should handle narrative and outreach, who should stay scoped to support, and what branch-level risks could derail us. Simulate multiple futures, include burnout risk, pressure failure modes, collaboration fragility, fallback if the lead stalls, and produce the final role split plus a concrete execution playbook that survives the highest-probability failure branches."
```

### UI Workflow

```bash
cd /Users/shreyvishen/ProCog/code/frontend
npm run build

cd /Users/shreyvishen/ProCog/code
python3 -m uvicorn backend.main:app --host 127.0.0.1 --port 8000 --reload
```

Then open `http://127.0.0.1:8000/demo`.

### Legacy Corpus Workflow

Register a corpus:

```bash
cd /Users/shreyvishen/ProCog/code
python3 -m backend.cli register-corpus --name sample --root-path /absolute/path/to/chat_logs
```

Compile it normally:

```bash
python3 -m backend.cli compile --corpus-id <corpus_id>
```

### RocketRide On The Chat-Log Path

RocketRide is wired only into chat-log ingestion and person-context extraction. It does not replace the runtime or orchestrator.

The flow is:

1. PreCog ingests raw chat logs into normalized messages.
2. PreCog optionally sends the corpus payload to RocketRide.
3. RocketRide returns structured people context.
4. PreCog merges that context into replica compilation and deploys the resulting agents through the normal runtime.

Compile a corpus with RocketRide:

```bash
python3 -m backend.cli compile \
  --corpus-id <corpus_id> \
  --use-rocketride \
  --rocket-pipeline-path /absolute/path/to/people_context.pipe
```

Or reuse an existing RocketRide task:

```bash
python3 -m backend.cli compile \
  --corpus-id <corpus_id> \
  --use-rocketride \
  --rocket-token <existing_task_token>
```

Expected RocketRide output shape:

```json
{
  "people": [
    {
      "display_name": "Alice",
      "person_id": "alice",
      "summary": "Alice is the execution-heavy technical lead who cuts scope and pushes the smallest viable loop.",
      "strengths": ["technical execution", "scope cutting", "debugging under pressure"],
      "risks": ["can get tunnel vision under urgency"],
      "relationships": ["Bob is best used as a quick reviewer and sounding board."],
      "deployment_recommendation": "Deploy Alice as the primary builder agent.",
      "confidence": 0.82
    }
  ]
}
```

RocketRide artifacts are stored in the corpus directory as:

- `rocketride_payload.json`
- `rocketride_context.json`

## Useful Commands

```bash
python3 -m backend.cli respond --person-id Ava --prompt "How would you handle the deadline?"
python3 -m backend.cli simulate --person-id Ava --task "Build the first runtime API under time pressure."
python3 -m backend.cli evaluate --person-id Ava
```

## Stored Artifacts

By default, runtime data is written under `.replica_data/`:

- `replicas/<person_id>/`
- `corpora/<corpus_id>/`
- `task_fit/<task_fit_id>.json`
- `orchestrations/<orchestration_id>.json`
- `workspaces/<task_fit_id>/<strategy>/`

Branch workspaces include:

- `AGENTS.md`
- `branch_trace.json`
- `artifact_ledger.json`
- `snapshots/step_*.json`

## Verification

Recent high-signal verification commands:

```bash
python3 -m compileall backend tests
python3 -m unittest tests.test_replica_system.ReplicaSystemTest.test_compile_corpus_can_merge_rocketride_people_context
python3 -m unittest tests.test_replica_system.ReplicaSystemTest.test_compiler_covers_all_messages_and_ranks_people
python3 -m unittest tests.test_replica_system.ReplicaSystemTest.test_dossier_orchestration_uses_agentic_stack_and_persists_artifacts
```

## Notes

- Hermes is preferred over Claude in the live planning path here.
- The conscious runtime does not see raw hidden dossier fields or held-out evaluator artifacts.
- RocketRide is optional and deliberately scoped to corpus enrichment only.
