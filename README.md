# PreCog

PreCog is a local-first decision product for choosing who should lead, who should support, and what execution path is most likely to work before a team commits to the wrong plan.

The shipped product includes:

- a FastAPI backend for dossier compilation, ranking, orchestration, simulation, and evaluation
- a React frontend that presents the workflow like a customer product instead of a developer console
- Hermes-on-Codex for agentic branch planning
- Gemini for the default backend reasoning layer
- RocketRide on the chat-log ingestion path only, for extracting people context from corpora before agents are compiled

This public repo is code-only. Private dossiers, chat logs, and local runtime artifacts are intentionally not committed.

## Repo Layout

- `backend/`: APIs, compiler, runtime, orchestrator, providers
- `frontend/`: landing page and customer-facing orchestration UI
- `rocketride/`: committed RocketRide pipeline assets used on the corpus path
- `tests/`: focused regression and system tests
- `run.sh`: one-command local startup and deep-run helper

## Local Setup

1. Copy [`.env.example`](/Users/shreyvishen/ProCog/code/.env.example) to `.env`.
2. Fill in `GEMINI_API_KEY`.
3. Keep your private `persons/` directory local at the repo root.

The app expects variables like:

```bash
GEMINI_API_KEY=your-gemini-key
GEMINI_MODEL=gemini-3-flash-preview
ROCKETRIDE_URI=http://127.0.0.1:5565
ROCKETRIDE_APIKEY=local-dev-key
ROCKETRIDE_APIKEY_GEMINI=your-gemini-key
ROCKETRIDE_PIPELINE_PATH=rocketride/people_context.pipe
```

## Fastest Way To Run

From the repo root:

```bash
chmod +x run.sh
./run.sh app
```

That command:

1. loads your local env
2. installs Python dependencies into `.venv`
3. builds the frontend
4. starts a local RocketRide server on `5565` or reuses one already running on that port
5. starts the FastAPI app on `8000`

Then open:

- [http://127.0.0.1:8000/](http://127.0.0.1:8000/)
- [http://127.0.0.1:8000/demo](http://127.0.0.1:8000/demo)

The demo UI updates by workflow stage and then reveals the selected team structure, branch outcomes, and final playbook. It does not surface raw backend logs or internal artifact dumps in the customer flow.

## Dossier Workflow With `persons/`

The dossier path is the main product path.

Compile the local dossiers:

```bash
python3 -m backend.cli compile-dossiers --root-path persons
```

Rank everyone for a scenario:

```bash
python3 -m backend.cli rank-task \
  --root-path persons \
  --task "We need to launch an AI college application coach in 36 hours, line up outreach to students and counselors, and keep the first release narrow enough to actually ship. Rank who should lead, who should support, and what the safest collaboration split is if someone burns out or loses focus."
```

Run a deep orchestration:

```bash
python3 -m backend.cli orchestrate \
  --root-path persons \
  --relationship peer \
  --max-branches 4 \
  --max-steps 4 \
  --task "We have 36 hours to decide who among Shrey, Navilan, Amrith, and Nilesh should lead an AI college application coach launch, who should own user research with students and counselors, who should carry narrative and outreach, and who should stay tightly scoped to implementation support if useful. Simulate multiple futures, include burnout risk, indecision, ego clashes, weak interviews, distribution failure, and overbuilding. Produce the final role split, collaboration structure, and the execution playbook that survives the highest-probability failure branches."
```

Or use the helper:

```bash
./run.sh ultra-deep
./run.sh ultra-deep "Replace this with any prompt you want."
./run.sh ultra-deep --max-branches 6 --max-steps 5 "Replace this with any prompt you want."
```

The demo UI also exposes `Branches to explore` and `Steps per branch` directly on the main setup screen, so depth is configurable in both the browser and CLI.

## RocketRide Setup And Use

RocketRide is intentionally scoped to one job in this product:

- read chat logs
- build grounded people context
- feed that context into the normal replica compiler

It does not replace the main orchestration runtime.

The committed pipeline is [people_context.pipe](/Users/shreyvishen/ProCog/code/rocketride/people_context.pipe). It uses:

- `webhook`
- `question`
- `llm_gemini`
- `response`

Start only RocketRide if you want to inspect that path separately:

```bash
./run.sh rocketride
```

Stop it:

```bash
./run.sh stop-rocketride
```

Register a chat corpus:

```bash
python3 -m backend.cli register-corpus --name sample --root-path /absolute/path/to/chat_logs
```

Compile that corpus with RocketRide enrichment:

```bash
python3 -m backend.cli compile \
  --corpus-id <corpus_id> \
  --use-rocketride \
  --rocket-pipeline-path rocketride/people_context.pipe
```

RocketRide artifacts are stored in the corpus directory as:

- `rocketride_payload.json`
- `rocketride_context.json`

## Manual Commands

Backend only:

```bash
./run.sh backend
```

Frontend build only:

```bash
./run.sh build
```

If you want classic dev mode for the frontend:

```bash
cd frontend
npm install
npm run dev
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

High-signal verification commands:

```bash
python3 -m compileall backend tests
python3 -m unittest tests.test_replica_system.ReplicaSystemTest.test_compile_corpus_can_merge_rocketride_people_context
python3 -m unittest tests.test_replica_system.ReplicaSystemTest.test_compiler_covers_all_messages_and_ranks_people
python3 -m unittest tests.test_replica_system.ReplicaSystemTest.test_dossier_orchestration_uses_agentic_stack_and_persists_artifacts
```

## Notes

- Hermes is preferred over Claude in the live planning path here.
- Gemini powers the default reasoning path.
- RocketRide is optional and intentionally limited to corpus enrichment.
- Private data like `persons/`, chat logs, and `.replica_data/` stays local and is ignored by git.
