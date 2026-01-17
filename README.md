# Confluence RAG Application

This is a Retrieval-Augmented Generation (RAG) application designed to provide an AI-powered search interface for multiple Confluence instances (both Cloud and Data Center). It allows users to ask questions in natural language and receive answers based on the content stored in their Confluence spaces.

## Features

- **Multi-instance Confluence support:** Connect to and search across multiple Confluence Cloud and Data Center instances.
- **Advanced Search:** Utilizes an `AdvancedCQLBuilder` to create optimized Confluence Query Language (CQL) queries from natural language input, including keyword analysis, phrase detection, and relevance boosting.
- **Intelligent Context Building:** An `AdvancedContextBuilder` extracts the most relevant passages from Confluence pages to construct an optimal context for the Language Model (LLM), managing token budgets and source diversity.
- **Authentication:** Supports various authentication methods, including API tokens and OAuth2 for Single Sign-On (SSO).
- **User Management:** Includes user preferences for allow/blocking Confluence spaces and role-based access control.
- **Cost Tracking & Rate Limiting:** Monitors LLM API costs and implements rate limiting to manage usage (placeholder implementation for now).

## Architecture

The application follows a modern web architecture:

-   **Backend:** Python-based using FastAPI.
-   **Frontend:** React and TypeScript with Next.js (not implemented in this phase).
-   **Database:** PostgreSQL for persistent data storage.
-   **LLM Integration:** Communicates with an OpenAI-compatible Language Model for generating responses (placeholder implementation for now).

## Getting Started

### 1. Project Setup

Clone the repository:

```bash
git clone https://github.com/your-repo/py_conf_rag.git
cd py_conf_rag
```

### 2. Backend Setup

The backend is built with Python and FastAPI.

#### Prerequisites

-   Python 3.12+
-   `uv` (for dependency management). Install it via `pip install uv` or `curl -LsSf https://astral.sh/uv/install.sh | sh`.

#### Installation

1.  Navigate to the project root:
    ```bash
    cd /home/titu/sources/py-workspace/py_conf_rag
    ```

2.  Install backend dependencies using uv:
    ```bash
    uv pip install .
    ```

3.  Set up environment variables. Copy the `.env.example` file to `.env` in the `backend/` directory and fill in the required values.

    ```bash
    cp backend/.env.example backend/.env
    # Edit backend/.env with your configuration
    ```

    **Important:** Generate strong `SECRET_KEY`, `JWT_SECRET_KEY`, and `ENCRYPTION_KEY` values.

#### Database Migrations

After configuring your `.env` file, apply database migrations using Alembic:

1.  Navigate to the backend directory:
    ```bash
    cd backend
    ```
2.  Initialize Alembic for the first time (if not already done):
    ```bash
    alembic init migrations
    ```
    *(Note: This step was already performed during setup. If you run it again, it will recreate the `migrations` directory and `alembic.ini`.)*
3.  Generate an initial migration (this will create tables for your models):
    ```bash
    alembic revision --autogenerate -m "Initial database setup"
    ```
4.  Apply the migration to your database:
    ```bash
    alembic upgrade head
    ```

#### Running the Backend

To start the FastAPI development server:

```bash
cd backend
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

The API documentation will be available at `http://localhost:8000/docs`.

### 3. Frontend Setup (Not Implemented Yet)

The frontend for this application is not yet implemented. It is planned to be a React/TypeScript application built with Next.js.

## Development

### Project Structure

```
.
├── backend/
│   ├── app/
│   │   ├── main.py                    # FastAPI entrypoint
│   │   ├── config/                    # Configuration settings
│   │   ├── api/                       # API routes
│   │   ├── core/                      # Core utilities (security, dependencies)
│   │   ├── db/                        # Database models and session management
│   │   ├── confluence/                # Confluence integration (client, search, OAuth2)
│   │   ├── llm/                       # LLM integration (client, cost tracking)
│   │   ├── services/                  # Business logic services
│   │   ├── schemas/                   # Pydantic schemas for data validation
│   │   ├── utils/                     # Utility functions
│   │   └── exceptions/                # Custom exceptions
│   ├── migrations/                    # Alembic migrations
│   ├── alembic.ini                    # Alembic configuration
│   └── .env.example                   # Example environment variables
├── pyproject.toml                     # Project dependencies (Poetry)
├── README.md                          # This file
├── GEMINI.md                          # Gemini-specific context and overview
└── ... (other project files)
```

## Contributing

Please refer to `IMPLEMENTATION_PLAN.md` for detailed information on the project's roadmap and design.

## License

*(Add license information here)*
