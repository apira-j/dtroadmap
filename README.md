# Digital Transformation Roadmap Generator

A multi-agent, multi-LLM RAG system that turns a short company description into a structured digital transformation roadmap. Every recommendation cites the research framework it comes from, and an evaluator agent scores the result before you see it.

![Architecture: a Streamlit dashboard and FastAPI service call an orchestrator of six agents, which share a vector index and a model router](docs/architecture.png)

## Results

On the Bikeshop example case:

- **Quality:** the final roadmap scored **88 to 92 out of 100** across runs (an average of an LLM critique and automatic structural and citation checks).
- **Size:** about **32,000 tokens and 6 model calls** for a full run.
- **Cost:** a repeated run is served entirely from the cache: **6 of 6 calls cached, estimated cost USD 0, 0.7 seconds**.
- **Routing:** sending only strategy and refinement to the stronger model worked best. "Quality" mode cost about 2.2 times more and took 43% longer, without a better score.

Each mode was run once, so small score differences are within normal variation.

![Evaluation tab: LLM score, automatic checks and final score of 92 out of 100](docs/evaluation.png)

## How it works

| Agent | What it does | Framework | Model |
|---|---|---|---|
| Planner | Reads the case and extracts the company, context and measurable objectives | Wade (2015) | Fast |
| Retrieval | Searches the framework papers for each agent, with no LLM call | All three | Local embeddings |
| Canvas analysis | Scores the maturity of the 7 action fields from 1 to 5 | Peter (2018) | Fast |
| Strategist | Defines purpose, value and pitfalls | Wade, Elia et al. (2024) | Strong |
| Roadmap generator | Drafts the roadmap, then refines it only if the case is complex | All three | Fast, then strong |
| Evaluator | Critiques consistency and feasibility, runs free automatic checks, and asks for one revision if the score is below 70 | All three | Local or fast |

- **Retrieval:** the papers are split into ~300-word chunks with 50 words of overlap, embedded locally with `bge-small-en-v1.5` and stored in Chroma, with a filter so each agent searches only its own framework.
- **Router:** every model call goes through one router that picks the model, falls back to a backup on errors or invalid JSON, logs the reason and estimates the cost.
- **Cache:** identical calls are answered from disk, so a repeated run costs nothing.
- **Responsible AI:** a second part of the project maps the system's risks (bias, over-trust in the score, accountability, the EU AI Act) and designs controls such as bias checks and a human approval step before delivery.

![Roadmap tab: the vision with its citations and five objectives with KPIs](docs/roadmap.png)

![Timeline of the initiatives over three phases, months 0 to 36](docs/timeline.png)

## Tech stack

Python, FastAPI, Streamlit, Chroma, sentence-transformers, Google Gemini (Flash-Lite and Flash), Ollama (Llama, optional), pytest.

## Run it locally

Requires Python 3.10 to 3.12 and a free Gemini API key from [Google AI Studio](https://aistudio.google.com/apikey).

```bash
git clone https://github.com/apira-j/dtroadmap.git
cd dtroadmap
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env               # then add your GEMINI_API_KEY
```

1. Add the framework papers to `data/corpus/` (see [data/corpus/README.md](data/corpus/README.md)).
2. Build the vector index once: `python -m ingestion.ingest`
3. Start the API: `uvicorn api.main:app --reload` (docs at http://localhost:8000/docs)
4. In a second terminal, start the dashboard: `streamlit run app/streamlit_app.py`
5. Click **Load Alexandra's Bikeshop**, then **Generate roadmap**.

You can also run the whole pipeline from the terminal with `python -m scripts.run_cli`, and run the tests with `pytest -q`.

Model names change often. If a call fails, list the models your key can use in AI Studio and update `FAST_MODEL` and `STRONG_MODEL` in `.env`. Ollama is optional: without it, the evaluator falls back to the fast Gemini model.

## API

| Endpoint | Purpose |
|---|---|
| `GET /health` | API status, index size, Ollama and Gemini availability |
| `GET /pipeline-info` | Models, routing table and agents |
| `POST /extract-text` | PDF upload to text |
| `POST /analyze` | Planner, retrieval, canvas and strategy |
| `POST /generate-roadmap` | Roadmap and evaluation |
| `POST /run` | Full pipeline in one call |
| `DELETE /cache` | Clear the LLM cache |

## Project structure

```
config.py               settings: models, paths, chunking, prices, routing mode
ingestion/              PDF to chunks to embeddings to Chroma (run once)
retrieval/              embedding model and search with a framework filter
llm_clients/            Gemini and Ollama behind one interface
routing/router.py       routing rules, fallback chain, cache, call log, cost estimate
cache/                  disk cache of model answers
agents/                 the six agents and their prompts
pipeline/orchestrator   agent order, conditional steps and audit log
api/main.py             FastAPI service
app/streamlit_app.py    dashboard (calls the API only)
tests/                  pytest
scripts/                run_cli.py, test_api.sh
data/corpus/            framework papers (not included, see its README)
```

## Limitations

- The quality score measures structure, citations and consistency, not whether the advice is correct for a real business.
- Costs are estimates from approximate prices in `config.py`.
- Running the evaluator on a local model was free but took about 20 minutes per run on a CPU-only laptop, so it falls back to Gemini by default.

Built for the *Multi-LLM Architectures & Eco-Responsible AI* module of the MSc in Artificial Intelligence at ECE Paris, 2026.
