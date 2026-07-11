# SQLSense 🧠⚡

An intelligent, schema-aware system that converts natural language queries to executable SQL using Large Language Models (LLMs), semantic vector retrieval, Abstract Syntax Tree (AST) validation, and secure sandboxed execution.

Developed as a B.Sc. Computer Science final-year project at the **University of Lagos**.

---

## 🌟 Overview

**SQLSense** bridges the gap between non-technical users and relational databases. Writing raw SQL requires knowing precise syntax, column names, constraints, and tables relationships. SQLSense eliminates this barrier by allowing users to query databases in plain English. 

Unlike naive NL2SQL approaches that paste the entire database schema into the LLM context (which is expensive, slow, and prone to context limit overflows or hallucinations), SQLSense uses **Semantic Retrieval (RAG)** to index the schema metadata and inject only the most relevant tables into the prompt. 

---

## 🛠️ Architecture & Workflow

SQLSense uses a multi-stage validation and execution pipeline:

```mermaid
graph TD
    A[User Natural Query] --> B[FAISS Semantic Retriever]
    Schema[(Database Schema)] -->|Extract Metadata| C[Schema Analyzer]
    C -->|Table Descriptions| B
    B -->|Top-K Relevant Tables| D[SQL Generator LLM]
    D -->|Generated SQL| E[SQL Validator SQLGlot]
    E -->|Syntax Error / Safety Violations| F{Is Valid AST?}
    F -->|No: Feedback Loop| D
    F -->|Yes| G[SQL Transpiler]
    G -->|Dialect Transpilation| H[SQL Sandboxed Executor]
    H -->|Explicit Read-Only Transaction + Rollback| I[Safe Execution Output]
    I --> J[React Data Grid UI]
```

1. **Schema Extraction & Semantic Indexing:** 
   * The `SchemaAnalyzer` extracts structural metadata (columns, data types, primary keys, foreign keys) using SQLAlchemy and generates descriptive text documents.
   * The `VectorRetriever` embeds these descriptions (via OpenAI, Gemini, or a lightweight offline TF-IDF fallback) and builds a local **FAISS (Facebook AI Similarity Search)** vector index.
2. **Context-Aware SQL Generation:** 
   * When a query is submitted, FAISS retrieves the top-2 most relevant tables to construct a highly focused context for the LLM (`SQLGenerator`), avoiding bloated prompt tokens and hallucinated tables.
3. **AST Validation & Security Guardrails:** 
   * The `SQLValidator` parses the query using **SQLGlot** to analyze the Abstract Syntax Tree (AST).
   * It checks for safety violations by blocking destructive nodes (`DROP`, `DELETE`, `UPDATE`, `INSERT`, `ALTER`, `CREATE`) and raw text injections.
4. **Self-Correction Feedback Loop:** 
   * If AST validation fails (syntax error or security violation), SQLSense feeds the error traceback back to the LLM up to a maximum of 3 times to self-correct the SQL query.
5. **Dialect Transpilation:** 
   * Once validated, the SQL query is transpiled using **SQLGlot** specifically for the target database engine dialect (SQLite, PostgreSQL, MySQL, Oracle).
6. **Sandboxed Read-Only Execution:** 
   * The `SQLExecutor` connects to the database, initiates an explicit transaction, executes the read-only query, fetches the results, and **immediately rolls back the transaction**. This guarantees that even if a destructive query somehow bypasses the parser, it can never persist changes to disk.

---

## 📂 Project Structure

```
FINAL-YEAR-PROJECT/
├── backend/                  # Django REST Framework Web API
│   ├── core/                 # Core NL2SQL intelligence modules
│   │   ├── schema_analyzer.py # Metadata extraction & description generation
│   │   ├── vector_retriever.py# FAISS indexing and table retrieval
│   │   ├── sql_generator.py  # LLM API connectors (Gemini, OpenAI, Groq, Ollama)
│   │   ├── sql_validator.py  # AST parsing, security scanning, correction loop
│   │   ├── sql_executor.py   # Read-only sandboxed database execution
│   │   ├── urls.py           # API routes (/api/connect/, /api/query/, /api/tables/)
│   │   └── views.py          # DRF view controllers and session management
│   ├── sqlsense_backend/     # Main Django configuration files
│   ├── generate_mock_db.py   # Populates mock E-commerce SQLite DB
│   ├── manage.py             # Django entry point
│   ├── scratch_debug.py      # Standalone pipeline debug script
│   └── scratch_test.py       # API integration verification script
├── demo_data/                # Sample databases
│   └── sqlsense_demo.db      # Generated SQLite demo database
├── frontend/                 # React + Vite Client Application
│   ├── src/
│   │   ├── App.tsx           # Dashboard UI with responsive panels
│   │   ├── index.css         # Modern dark-mode glassmorphic styling
│   │   └── main.tsx          # React application root
│   ├── package.json          # Node dependencies
│   ├── tailwind.config.js    # Tailwind layout variables
│   └── vite.config.ts        # Vite proxy rules (port 3001 -> backend port 8001)
├── details.txt               # B.Sc. project thesis draft & details
├── project.docx              # Project thesis document
└── .gitignore                # Git files exclusion rules
```

---

## ⚡ Setup & Run Instructions

### 1. Prerequisites
Ensure you have the following installed on your machine:
* Python 3.10+
* Node.js v18+ & npm

---

### 2. Backend Setup
1. Navigate to the `backend/` directory:
   ```bash
   cd backend
   ```
2. Create and activate a Python virtual environment:
   ```bash
   python -m venv venv
   # On Windows (PowerShell/CMD):
   .\venv\Scripts\activate
   # On macOS/Linux:
   source venv/bin/activate
   ```
3. Install required Python packages. (Create a `requirements.txt` file or run pip directly):
   ```bash
   pip install django djangorestframework django-cors-headers sqlalchemy faiss-cpu numpy requests sqlglot
   ```
4. Generate the demo E-commerce database containing mockup data:
   ```bash
   python generate_mock_db.py
   ```
5. Start the Django REST Framework server on port `8001`:
   ```bash
   python manage.py runserver 8001
   ```

---

### 3. Frontend Setup
1. Navigate to the `frontend/` directory:
   ```bash
   cd ../frontend
   ```
2. Install npm dependencies:
   ```bash
   npm install
   ```
3. Start the Vite development client:
   ```bash
   npm run dev
   ```
4. Open your browser and navigate to the local URL (usually `http://localhost:3001`).

---

### 4. Running a Standalone Integration Test
To run a full end-to-end command-line test of the pipeline (connecting, indexing, querying, and executing):
1. Keep the Django backend running on port `8001`.
2. Open a separate terminal, navigate to the `backend/` folder, and activate the virtual environment.
3. Run the integration test script:
   ```bash
   python scratch_test.py
   ```

---

## 🚀 Future Enhancements (What to Build/Update Next)

As you prepare to present or release the project, here is the roadmap of features to build next:

### 1. Persistent User Accounts & Session Management
* **Current State:** The backend stores the database connection state in a single global in-memory dictionary (`ACTIVE_SESSION`). This means only one connection can exist at a time.
* **Next Step:** Replace the in-memory cache with database-backed session tables or Redis, allowing multiple users to connect to their own separate databases concurrently. Implement simple authentication (login/signup) using Django REST Framework JWT tokens.

### 2. Query History & Saved Snippets
* **Next Step:** Implement a database model `QueryLog` to save past natural language queries, their generated SQL, execution speed, and timestamps. Show this query history inside a sidebar in the React frontend so users can rerun or copy past queries.

### 3. Dynamic Charts & Data Visualizations
* **Next Step:** Create an automatic chart generator on the frontend. When query results are returned, analyze the columns (e.g., if there's a categorical column and a numeric column, recommend a Bar/Pie Chart). Use library packages like `recharts` or `chart.js` to render beautiful visual analytics widgets.

### 4. Direct Table/Column Schema Custom Documentation
* **Current State:** The vector retriever relies entirely on table names, column names, and relations to retrieve context.
* **Next Step:** Allow administrators to write custom text documentation or comments for tables/columns directly in the UI (e.g., "The `status` column represents whether an order is pending, shipped, or returned"). Append this documentation to the descriptions in the FAISS index to drastically improve semantic matching.

### 5. Local Offline Semantic Embedding Model
* **Current State:** Relies on a TF-IDF keyword vocabulary match for offline vector indexing.
* **Next Step:** Integrate a lightweight local sentence transformer model (e.g., `all-MiniLM-L6-v2`) via `sentence-transformers` or `onnxruntime` to allow true local semantic embeddings without needing an OpenAI or Gemini API key.

---

## 📄 License
This project is prepared for the Department of Computer Science, University of Lagos.
Designed and Developed by **Ibrahim Olawale**.
