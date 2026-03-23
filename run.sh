#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$ROOT_DIR"

PRECOG_HOST_DEFAULT="127.0.0.1"
PRECOG_PORT_DEFAULT="8000"
ROCKETRIDE_PORT_DEFAULT="5565"
ROCKETRIDE_TAG_DEFAULT="server-v3.1.1-prerelease"

load_env() {
  for env_file in ".env" ".env.local"; do
    if [[ -f "$ROOT_DIR/$env_file" ]]; then
      set -a
      # shellcheck disable=SC1090
      source "$ROOT_DIR/$env_file"
      set +a
    fi
  done

  export GEMINI_MODEL="${GEMINI_MODEL:-gemini-3-flash-preview}"
  export PRECOG_HOST="${PRECOG_HOST:-$PRECOG_HOST_DEFAULT}"
  export PRECOG_PORT="${PRECOG_PORT:-$PRECOG_PORT_DEFAULT}"
  export ROCKETRIDE_PORT="${ROCKETRIDE_PORT:-$ROCKETRIDE_PORT_DEFAULT}"
  export ROCKETRIDE_URI="${ROCKETRIDE_URI:-http://127.0.0.1:${ROCKETRIDE_PORT}}"
  export ROCKETRIDE_APIKEY="${ROCKETRIDE_APIKEY:-local-dev-key}"
  export ROCKETRIDE_PIPELINE_PATH="${ROCKETRIDE_PIPELINE_PATH:-rocketride/people_context.pipe}"
  export ROCKETRIDE_APIKEY_GEMINI="${ROCKETRIDE_APIKEY_GEMINI:-${GEMINI_API_KEY:-}}"
}

require_cmd() {
  if ! command -v "$1" >/dev/null 2>&1; then
    echo "Missing required command: $1" >&2
    exit 1
  fi
}

ensure_python() {
  require_cmd python3
  if [[ ! -d "$ROOT_DIR/.venv" ]]; then
    python3 -m venv "$ROOT_DIR/.venv"
  fi
  # shellcheck disable=SC1091
  source "$ROOT_DIR/.venv/bin/activate"
  if python - <<'PY' >/dev/null 2>&1
import importlib
for module in ("fastapi", "uvicorn", "openai", "rocketride", "backend.main"):
    importlib.import_module(module)
PY
  then
    return
  fi

  python -m ensurepip --upgrade || true
  python -m pip install setuptools wheel
  python -m pip install --no-build-isolation -e .
}

ensure_frontend() {
  require_cmd npm
  if [[ ! -d "$ROOT_DIR/frontend/node_modules" ]]; then
    (cd "$ROOT_DIR/frontend" && npm install)
  fi
}

build_frontend() {
  ensure_frontend
  (cd "$ROOT_DIR/frontend" && npm run build)
}

ensure_rocketride_repo() {
  require_cmd git
  require_cmd pnpm
  if [[ ! -d "$ROOT_DIR/.vendor/rocketride-server/.git" ]]; then
    mkdir -p "$ROOT_DIR/.vendor"
    git clone --branch "$ROCKETRIDE_TAG_DEFAULT" --depth 1 https://github.com/rocketride-org/rocketride-server.git "$ROOT_DIR/.vendor/rocketride-server"
  fi
}

ensure_rocketride_dist() {
  ensure_rocketride_repo
  if [[ -x "$ROOT_DIR/.vendor/rocketride-server/dist/server/engine" ]]; then
    return
  fi

  (
    cd "$ROOT_DIR/.vendor/rocketride-server"
    pnpm install
    ./builder server:download
    ./builder nodes:sync ai:sync client-python:sync-source
  )
}

start_rocketride() {
  load_env
  ensure_rocketride_dist

  mkdir -p "$ROOT_DIR/tmp"
  local pid_file="$ROOT_DIR/tmp/rocketride.pid"
  local log_file="$ROOT_DIR/tmp/rocketride.log"

  if lsof -nP -iTCP:"$ROCKETRIDE_PORT" -sTCP:LISTEN >/dev/null 2>&1; then
    echo "RocketRide already available on $ROCKETRIDE_URI"
    return
  fi

  if [[ -f "$pid_file" ]] && kill -0 "$(cat "$pid_file")" >/dev/null 2>&1; then
    echo "RocketRide already running on PID $(cat "$pid_file")"
    return
  fi

  if [[ -z "${ROCKETRIDE_APIKEY_GEMINI:-}" ]]; then
    echo "Missing GEMINI_API_KEY or ROCKETRIDE_APIKEY_GEMINI in .env" >&2
    exit 1
  fi

  (
    cd "$ROOT_DIR/.vendor/rocketride-server/dist/server"
    ROCKETRIDE_APIKEY="$ROCKETRIDE_APIKEY" \
    ROCKETRIDE_APIKEY_GEMINI="$ROCKETRIDE_APIKEY_GEMINI" \
    ./engine ai/eaas.py --port="$ROCKETRIDE_PORT" >"$log_file" 2>&1 </dev/null &
    echo $! >"$pid_file"
  )

  echo "RocketRide starting on $ROCKETRIDE_URI"
  echo "Log: $log_file"

  for _ in {1..30}; do
    if lsof -nP -iTCP:"$ROCKETRIDE_PORT" -sTCP:LISTEN >/dev/null 2>&1; then
      echo "RocketRide is ready"
      return
    fi
    sleep 1
  done

  echo "RocketRide did not become ready in time. Check $log_file" >&2
  exit 1
}

stop_rocketride() {
  local pid_file="$ROOT_DIR/tmp/rocketride.pid"
  if [[ -f "$pid_file" ]] && kill -0 "$(cat "$pid_file")" >/dev/null 2>&1; then
    kill "$(cat "$pid_file")"
    rm -f "$pid_file"
    echo "RocketRide stopped"
  else
    echo "RocketRide is not running"
  fi
}

run_app() {
  load_env
  ensure_python
  build_frontend
  start_rocketride
  python -m uvicorn backend.main:app --host "$PRECOG_HOST" --port "$PRECOG_PORT"
}

run_backend_only() {
  load_env
  ensure_python
  python -m uvicorn backend.main:app --host "$PRECOG_HOST" --port "$PRECOG_PORT"
}

run_ultra_deep() {
  load_env
  ensure_python
  local prompt=""
  local root_path="persons"
  local relationship="peer"
  local max_branches="${ULTRA_DEEP_BRANCHES:-4}"
  local max_steps="${ULTRA_DEEP_STEPS:-4}"

  while [[ $# -gt 0 ]]; do
    case "$1" in
      --max-branches)
        max_branches="$2"
        shift 2
        ;;
      --max-steps)
        max_steps="$2"
        shift 2
        ;;
      --root-path)
        root_path="$2"
        shift 2
        ;;
      --relationship)
        relationship="$2"
        shift 2
        ;;
      *)
        prompt="${prompt:+$prompt }$1"
        shift
        ;;
    esac
  done

  if [[ -z "$prompt" ]]; then
    prompt="We have 36 hours to decide who should lead an AI college application coach launch, who should own user research with students and counselors, who should own narrative and outreach, and who should stay tightly scoped to implementation support if useful. Simulate multiple futures, include burnout risk, indecision, ego clashes, weak interviews, distribution failure, and overbuilding. Rank everyone, recommend the best collaboration structure, and reverse-engineer the winning execution playbook with checkpoints, fallback moves, and the first 12 hours broken down concretely."
  fi

  python -m backend.cli orchestrate \
    --root-path "$root_path" \
    --relationship "$relationship" \
    --max-branches "$max_branches" \
    --max-steps "$max_steps" \
    --task "$prompt"
}

show_help() {
  cat <<'EOF'
Usage: ./run.sh <command>

Commands:
  app            Start RocketRide, build the frontend, and run the FastAPI app on http://127.0.0.1:8000
  backend        Run only the FastAPI backend
  rocketride     Start the local RocketRide server on http://127.0.0.1:5565
  stop-rocketride Stop the local RocketRide server started by this script
  build          Build the frontend bundle
  ultra-deep     Run the dossier workflow against persons/ with a deep prompt
                 Optional flags: --max-branches N --max-steps N --root-path PATH --relationship TYPE
  help           Show this help message
EOF
}

main() {
  local cmd="${1:-app}"
  shift || true

  case "$cmd" in
    app)
      run_app
      ;;
    backend)
      run_backend_only
      ;;
    rocketride)
      start_rocketride
      ;;
    stop-rocketride)
      stop_rocketride
      ;;
    build)
      ensure_python
      build_frontend
      ;;
    ultra-deep)
      run_ultra_deep "$@"
      ;;
    help|-h|--help)
      show_help
      ;;
    *)
      echo "Unknown command: $cmd" >&2
      show_help
      exit 1
      ;;
  esac
}

main "$@"
