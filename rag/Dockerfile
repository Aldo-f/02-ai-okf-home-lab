FROM python:3.12-slim-bookworm
ENV PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1 HF_HOME=/models TRANSFORMERS_CACHE=/models TOKENIZERS_PARALLELISM=false OMP_NUM_THREADS=2 MKL_NUM_THREADS=2
WORKDIR /app
RUN apt-get update && apt-get install -y --no-install-recommends libgomp1 curl && rm -rf /var/lib/apt/lists/*
COPY requirements-container.txt .
RUN pip install --no-cache-dir --index-url https://download.pytorch.org/whl/cpu torch==2.6.0+cpu && pip install --no-cache-dir -r requirements-container.txt
RUN python -c "from sentence_transformers import SentenceTransformer; SentenceTransformer('all-MiniLM-L6-v2')"
COPY rag_api.py rag_query.py query_classifier.py llm_answer.py chat_logger.py ./
RUN useradd -u 10001 -m rag && mkdir -p /data/chat-logs /models && chown -R rag:rag /app /data /models
USER 10001
EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=5s --start-period=120s CMD curl -fsS http://127.0.0.1:8000/health || exit 1
CMD ["uvicorn","rag_api:app","--host","0.0.0.0","--port","8000","--workers","1"]
