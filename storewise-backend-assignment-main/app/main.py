# Main entry point for the task management api
from fastapi import FastAPI, HTTPException, Depends
from models import Task, Base, engine, SessionLocal
from sqlalchemy.orm import Session
from sqlalchemy import text
from pydantic import BaseModel, Field
from datetime import datetime
from typing import List, Optional, Dict

# Business logic is kept in a separate file to keep the router clean
import tasks_logic

# standard fastapi app initialization
app = FastAPI(
    title="StoreWise Task Management",
    description="Backend service for tracking tasks, their hierarchies and simulation.",
    version="2.1.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

# create the db tables on startup if they don't exist
Base.metadata.create_all(bind=engine)

# db session dependency for our routes
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# --- Data Models (Pydantic) ---

# base schema for incoming task data
class TaskSchema(BaseModel):
    name: str
    description: Optional[str] = None
    due_date: str = Field(..., description="ISO 8601 timestamp string")
    priority: int = 1
    status: str = "pending"
    parent_id: Optional[int] = None
    duration: int = 0

# response schema with system-generated IDs and timestamps
class TaskResponse(TaskSchema):
    id: int
    created_at: datetime
    
    class Config:
        from_attributes = True

# --- API Endpoints ---

# 1. Basic CRUD operations

@app.get("/tasks", response_model=List[TaskResponse])
def fetch_all_tasks(db: Session = Depends(get_db)):
    # fetches all tasks from the db via our logic function
    return tasks_logic.get_all_tasks(db)

@app.post("/tasks", response_model=TaskResponse)
def add_new_task(task: TaskSchema, db: Session = Depends(get_db)):
    # adds a new task with the provided metadata
    return tasks_logic.create_task(db, task.model_dump())

@app.delete("/tasks/{id}")
def remove_task(id: int, db: Session = Depends(get_db)):
    # removes a task by ID. if it's not there, it'll raise a 404.
    return tasks_logic.delete_task(db, id)

# 2. Hierarchy & Relationships

@app.get("/tasks/groups", response_model=Dict[Optional[int], List[TaskResponse]])
def fetch_grouped_tasks(db: Session = Depends(get_db)):
    # returns tasks grouped by their parent_id
    return tasks_logic.get_grouped_tasks(db)

@app.get("/tasks/leaves", response_model=List[TaskResponse])
def fetch_leaf_tasks(db: Session = Depends(get_db)):
    # finds tasks with no sub-tasks (children)
    return tasks_logic.get_leaf_tasks(db)

@app.get("/tasks/{id}/siblings")
def fetch_sibling_count(id: int, db: Session = Depends(get_db)):
    # counts other tasks that share the same parent as the given task
    return tasks_logic.get_sibling_count(db, id)

@app.get("/tasks/relationship/{id_a}/{id_b}")
def check_nesting_relationship(id_a: int, id_b: int, db: Session = Depends(get_db)):
    # helps identify if one task is a descendant (subtask) of the other
    return tasks_logic.check_task_relationship(db, id_a, id_b)

# 3. Search & Advanced Filtering

@app.get("/tasks/search")
def search_tasks_fuzzy(query: str, limit: int = 70, db: Session = Depends(get_db)):
    # performs a fuzzy search on task names using rapidfuzz
    return tasks_logic.fuzzy_search(db, query, limit)

@app.get("/tasks/urgent", response_model=List[TaskResponse])
def fetch_urgent_tasks(db: Session = Depends(get_db)):
    # finds priority 1 tasks that are due today or tomorrow
    return tasks_logic.get_urgent_tasks(db)

@app.get("/tasks/reports/custom-sql")
def fetch_custom_sql_report(db: Session = Depends(get_db)):
    # custom raw sql query for a specific report
    # Filters: date range (late aug/early sept 2024), not logic 'completed', not Sunday
    
    # query is written in multi-line format for easier maintenance
    raw_query = text("""
        SELECT * 
        FROM tasks 
        WHERE (created_at BETWEEN '2024-08-26' AND '2024-09-10')
          AND status != 'completed'
          AND strftime('%w', created_at) != '0'
        ORDER BY created_at DESC
    """)
    
    cursor = db.execute(raw_query)
    # manual mapping for json serialization
    return [dict(row._mapping) for row in cursor]

# 4. Simulation Hooks

@app.post("/tasks/simulation/run")
def run_worker_simulation(n_workers: int = 3, db: Session = Depends(get_db)):
    # triggers a parallel task execution simulation based on duration
    return tasks_logic.run_task_simulation(db, n_workers)

# --- Entry/Health Check ---
@app.get("/")
def home():
    # basic entry point to confirm the api is running
    return {
        "api": "StoreWise Task Manager",
        "docs_url": "/docs",
        "status": "Healthy"
    }

# Maintaining placeholders for other questions from original main.py if needed, 
# but focusing on requested questions 1-5.
