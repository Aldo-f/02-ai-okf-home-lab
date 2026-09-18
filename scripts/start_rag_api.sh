#!/bin/bash
# Start RAG API server
cd /home/aldo/dev/02-ai-okf-home-lab
export PYTHONPATH=/home/aldo/dev/02-ai-okf-home-lab:$PYTHONPATH
./venv_rag/bin/python -m uvicorn rag_api:app --app-dir /home/aldo/dev/02-ai-okf-home-lab/rag --host 0.0.0.0 --port 8000
