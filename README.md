# Tenancy Rights Advisor — Streamlit

A polished Streamlit interface for the Hybrid RAG pipeline in `MainMTA_2021(2).ipynb`.

## Project layout

```text
Tenancy_Rights_Advisor_Streamlit/
├── app.py
├── requirements.txt
├── .env.example
├── .gitignore
├── README.md
├── app/
│   ├── __init__.py
│   └── rag_engine.py
├── assets/
└── Data/
    └── raw/
```

Place the extracted `Tenancy_qdrant.db/` folder in the project root, beside `app.py`.

## 1. Export your existing database from Colab

Run notebook cell 21. Download `Tenancy_qdrant.zip`, extract it, and copy the resulting `Tenancy_qdrant.db` folder into this project root. The notebook creates the `tenancy_act_hybrid` collection with dense vector name `dense` and sparse vector name `sparse`.

## 2. Open in VS Code

Extract this project ZIP, then use **File → Open Folder** and select `Tenancy_Rights_Advisor_Streamlit`.

## 3. Create a virtual environment (Windows terminal)

```bat
py -m venv .venv
.venv\Scripts\activate
python -m pip install --upgrade pip
pip install -r requirements.txt
```

## 4. Configure Gemini

Copy `.env.example` to `.env` and add your key:

```env
GEMINI_API_KEY=your_actual_key
```

Do not commit `.env` or share your key.

## 5. Run

```bat
python -m streamlit run app.py
```

## What is connected

The adapter follows the notebook's retrieval flow: Gemini query rewriting → Qdrant hybrid dense + BM25 search → Cross-Encoder reranking → MMR selection → grounded Gemini answer. It uses the same collection name, vector names, embedding model, sparse model, reranker, and LLM model specified in the notebook.

The app shows retrieved passage previews in expandable source panels. It does not rebuild the database or reprocess the PDFs at startup.

## Notes

- First run downloads the Hugging Face embedding and reranker models; allow time for this.
- Keep the Qdrant database folder intact.
- The `.env` key name may be either `GEMINI_API_KEY` or `GOOGLE_API_KEY`; this project uses `GEMINI_API_KEY`.
- The Model Tenancy Act is a model framework; do not assume it automatically applies in every state.
