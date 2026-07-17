"#!/bin/bash"
# Convenience entry-point for running the bot locally.
cd "$(dirname "$0")" || exit 1
source .venv/bin/activate 2>/dev/null || true
python -m autobot_report.bot "$@"
