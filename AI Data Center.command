#!/bin/bash

cd "$HOME/AI_Projects/DataCenter_AI" || exit 1

source .venv/bin/activate

python -m streamlit run app.py \
  --server.address localhost \
  --server.port 8501 \
  --server.headless false
