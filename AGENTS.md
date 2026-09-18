# AGENTS.md — 02-ai-okf-home-lab

RAG documentation system for the OKF home-lab. Indexes a MkDocs multilingual site and serves answers via FastAPI.

## Structure

```
02-ai-okf-home-lab/
├── rag/                      # RAG pipeline
│   ├── rag_query.py          # sentence-transformers + FAISS/Mem0 retrieval
│   ├── query_classifier.py   # gates greetings/off-topic
│   ├── llm_answer.py         # freellm/auto grounded answers
│   └── rag_api.py            # FastAPI /search endpoint
├── hooks/                    # MkDocs build hooks
│   ├── lightbox.py           # image lightbox
│   ├── slugmap.py            # slug map + language-switch interceptor
│   ├── chat.py               # chat widget integration
│   └── pagefind.py           # Pagefind full-text search
├── documentation_watcher/    # watches docs for changes, re-indexes
├── specs/                    # Spec-kit feature specs
├── mkdocs.en.yml             # EN build config
├── mkdocs.nl.yml             # NL build config
└── okf_test_suite.py         # integration test runner
```

## Commands

```bash
# Build docs
mkdocs build -f mkdocs.en.yml --strict
mkdocs build -f mkdocs.nl.yml --strict

# Dev server
mkdocs serve -f mkdocs.en.yml

# Run RAG tests
python3 -m pytest tests/rag/ -v
python3 -m pytest tests/api/ -v

# Run full test suite
python3 okf_test_suite.py
```

## Conventions

- **MkDocs INHERIT pattern**: `mkdocs.en.yml` and `mkdocs.nl.yml` both inherit from a base config; INHERIT replaces list values instead of merging
- **Hooks over plugins**: Custom behavior via MkDocs hooks (Python functions), not custom plugins
- **RAG is read-only**: The pipeline reads docs from the MkDocs build output, never writes back
- **Mem0 integration**: Uses Mem0 for conversational memory on top of FAISS retrieval
- **Multilingual**: EN/NL parity required; slugmap hook ensures consistent URLs across languages

## Anti-patterns

- ❌ Don't add custom MkDocs plugins when a hook suffices
- ❌ Don't hardcode paths — use `__HOME__` or relative paths
- ❌ Don't commit `site/` build output
- ❌ Don't add providers to the RAG pipeline without updating `rag/llm_answer.py`
