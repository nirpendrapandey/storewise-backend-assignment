# StoreWise - Task Management API

This is a simple FastAPI backend for managing tasks. It handles things like nesting (parent-child tasks), fuzzy searching, and has a built-in simulation engine to see how tasks would run in parallel.

The project is structured to keep the API layer simple and the business logic in its own file.

---

## Core Features

### 1. Task Hierarchy
- Track parent and child relationships automatically.
- Check if one task is a subtask of another (deep nesting supported).
- Count sibling tasks that share the same parent.

### 2. Search and Reports
- Fuzzy search matches task names even if there are small typos.
- Urgent task filter for priority 1 tasks due soon.
- Custom SQL reporting for specific date ranges and status checks.

### 3. Execution Simulation
- Multi-threaded simulation to see tasks running concurrently.
- Configurable worker pool size.

---

## Tech Stack
- FastAPI for the web framework.
- SQLAlchemy for database interactions (SQLite).
- RapidFuzz for the fuzzy search logic.

---

## Getting Started

### 1. Install dependencies
```bash
pip install -r requirements.txt
pip install rapidfuzz
```

### 2. Run the application
```bash
uvicorn app.main:app --reload
```

### 3. API Documentation
Once the server is running, you can find the auto-generated documentation here:
- Swagger UI: http://localhost:8000/docs

---

## Project Structure
- app/main.py: Handles the routing and request/response models.
- app/tasks_logic.py: Contains the actual logic and database queries.
- app/models.py: Database schema definition for the Task table.

---

## Notes
- Recursive check for subtasks includes a cycle check to prevent infinite loops.
- Simulation execution time is calculated as duration / 10 seconds.
- Fuzzy search uses a ratio-based scorer with a default threshold of 70.