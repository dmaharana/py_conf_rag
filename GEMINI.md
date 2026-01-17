# Project Overview

This project is a Retrieval-Augmented Generation (RAG) application designed to provide an AI-powered search interface for multiple Confluence instances (both Cloud and Data Center). It allows users to ask questions in natural language and receive answers based on the content stored in their Confluence spaces.

The application is in the early stages of development, with a detailed implementation plan available in `IMPLEMENTATION_PLAN.md`.

## Key Features (from Implementation Plan)

- **Multi-instance Confluence support:** Connect to and search across multiple Confluence Cloud and Data Center instances.
- **Advanced Search:** Utilizes an `AdvancedCQLBuilder` to create optimized Confluence Query Language (CQL) queries from natural language input. This includes keyword analysis, phrase detection, and relevance boosting.
- **Intelligent Context Building:** An `AdvancedContextBuilder` extracts the most relevant passages from Confluence pages to construct an optimal context for the Language Model (LLM), managing token budgets and source diversity.
- **Authentication:** Supports various authentication methods, including API tokens and OAuth2 for Single Sign-On (SSO).
- **User Management:** Includes user preferences for allow/blocking Confluence spaces and role-based access control.
- **Cost Tracking & Rate Limiting:** Monitors LLM API costs and implements rate limiting to manage usage.

## Architecture

The application is designed with a modern web architecture:

- **Backend:** A Python-based backend powered by the **FastAPI** framework. It handles business logic, Confluence integration, and communication with the LLM.
- **Frontend:** A **React** and **TypeScript** single-page application (SPA) built with **Next.js** for a modern user experience.
- **Database:** A **PostgreSQL** database is used for storing user data, preferences, tokens, and other application state.
- **LLM Integration:** The backend communicates with an **OpenAI-compatible** Language Model to generate answers.

## Project Structure

The project is structured with a clear separation between the backend and frontend components. The core application logic resides in the `backend/` directory (as outlined in the `IMPLEMENTATION_PLAN.md`).

- `main.py`: The main entry point for the Python application (currently a placeholder).
- `pyproject.toml`: The project's configuration file, which will contain dependencies and build settings.
- `IMPLEMENTATION_PLAN.md`: The primary source of truth for the project's design and intended functionality.
- `reference/`: Contains code snippets and guides that inform the implementation, such as `cql_optimization_guide.py` and `context_building_complete.py`.

# Building and Running

*TODO: Add build and run commands once the initial implementation is complete.*

Based on the implementation plan, the following commands will likely be used:

**Backend (FastAPI):**
```bash
# Install dependencies
pip install -r backend/requirements.txt

# Run the development server
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

**Frontend (Next.js):**
```bash
# Navigate to the frontend directory
cd frontend/

# Install dependencies
npm install

# Run the development server
npm run dev
```

# Development Conventions

The codebase (as seen in the `reference` directory and `IMPLEMENTATION_PLAN.md`) follows modern Python best practices:

- **Type Hinting:** All functions and variables are strongly typed using Python's `typing` module.
- **Clean Architecture:** The code is organized into layers (API, services, database) with a clear separation of concerns.
- **Asynchronous Code:** The backend leverages `async` and `await` for non-blocking I/O operations, making it highly performant.
- **Configuration Management:** A `Pydantic` settings management class is used to handle environment variables and application configuration.
- **Dependency Injection:** FastAPI's dependency injection system is used to manage dependencies like database sessions and services.
