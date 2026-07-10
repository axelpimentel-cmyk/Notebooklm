# NotebookLM Lite

A small self-hosted app that replicates NotebookLM's core workflow — upload
source documents, ask questions grounded in them (with citations), and
generate summaries — using the Claude API.

## Setup

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # then fill in ANTHROPIC_API_KEY
```

## Run

```bash
streamlit run app.py
```

Then open the printed local URL. You can also paste your API key directly
into the sidebar instead of using a `.env` file.

## Usage

1. Upload one or more `.txt`, `.md`, or `.pdf` files in the sidebar as sources.
2. Use the **Chat** tab to ask questions — answers are grounded in your
   sources and cite them as `[Source N]`.
3. Use the **Summary** tab to generate an overview and key topics across all
   loaded sources.
