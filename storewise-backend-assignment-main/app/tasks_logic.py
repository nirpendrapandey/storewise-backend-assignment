from sqlalchemy.orm import Session
from models import Task
from datetime import datetime, timedelta, date
from fastapi import HTTPException
from collections import defaultdict
from rapidfuzz import process, fuzz
import time
import concurrent.futures

# --- Basic Task Management ---

def get_all_tasks(db: Session):
    # just return everything we have in the tasks table
    return db.query(Task).all()

def create_task(db: Session, task_data: dict):
    # we need to turn the due_date string into a datetime object 
    # before saving it to sqlite
    if isinstance(task_data.get('due_date'), str):
        try:
            task_data['due_date'] = datetime.fromisoformat(task_data['due_date'])
        except ValueError:
            # if the date format is messed up, we should let the user know
            raise HTTPException(status_code=400, detail="Invalid date format. Please use ISO format.")

    new_task = Task(**task_data)
    db.add(new_task)
    db.commit()
    db.refresh(new_task)
    return new_task

def delete_task(db: Session, id: int):
    # first, find the task. if it's not there, 404.
    task = db.query(Task).filter(Task.id == id).first()
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    
    db.delete(task)
    db.commit()
    return {"message": "Task deleted successfully"}

# --- Hierarchy & Grouping ---

def get_grouped_tasks(db: Session):
    # pulls all tasks and sorts them by parent_id and creation date
    tasks = db.query(Task).order_by(Task.parent_id, Task.created_at.desc()).all()
    
    # helper for grouping by parent_id
    groups = defaultdict(list)
    for t in tasks:
        groups[t.parent_id].append(t)
    
    return groups

def get_leaf_tasks(db: Session):
    # finds tasks that have no children (subtasks)
    # we check which IDs are NOT present in the parent_id column
    child_owners = db.query(Task.parent_id).filter(Task.parent_id.isnot(None)).distinct().subquery()
    
    return db.query(Task).filter(~Task.id.in_(child_owners)).all()

def get_sibling_count(db: Session, task_id: int):
    # counts other tasks that have the same parent_id
    target = db.query(Task).filter(Task.id == task_id).first()
    if not target:
        raise HTTPException(status_code=404, detail="Task not found")
    
    count = db.query(Task).filter(
        Task.parent_id == target.parent_id,
        Task.id != task_id
    ).count()
    
    return {"task_id": task_id, "sibling_count": count}

def check_task_relationship(db: Session, id1: int, id2: int):
    # determines if one task is a subtask of the other
    def is_ancestor(potential_child_id, target_parent_id):
        # set to track visited nodes and prevent infinite loops
        seen = set()
        curr = potential_child_id
        
        while curr is not None:
            if curr in seen:
                break 
            seen.add(curr)
            
            node = db.query(Task).filter(Task.id == curr).first()
            if not node or node.parent_id is None:
                break
            
            if node.parent_id == target_parent_id:
                return True
                
            curr = node.parent_id
        return False

    if is_ancestor(id1, id2):
        return "TASK_1_IS_SUBTASK_OF_TASK_2"
    if is_ancestor(id2, id1):
        return "TASK_2_IS_SUBTASK_OF_TASK_1"
    
    return "NONE"

# --- Search & Filtering ---

def get_urgent_tasks(db: Session):
    # finds priority 1 tasks that are due today or tomorrow
    today = date.today()
    tomorrow = today + timedelta(days=1)
    
    # need to cover the full range of both days
    start = datetime.combine(today, datetime.min.time())
    end = datetime.combine(tomorrow, datetime.max.time())
    
    return db.query(Task).filter(
        Task.due_date >= start,
        Task.due_date <= end,
        Task.priority == 1
    ).all()

def fuzzy_search(db: Session, query: str, threshold: int = 70):
    # uses rapidfuzz to find task names similar to the input string
    if not query:
        return []
    
    all_tasks = db.query(Task).all()
    if not all_tasks:
        return []
        
    names = [t.name for t in all_tasks]
    
    # get matches that meet the threshold
    matches = process.extract(
        query, 
        names, 
        scorer=fuzz.ratio, 
        score_cutoff=threshold
    )
    
    results = []
    for m_name, score, idx in matches:
        t = all_tasks[idx]
        # include the score in the response for debugging/clarity
        results.append({
            "id": t.id,
            "name": t.name,
            "description": t.description,
            "due_date": t.due_date,
            "priority": t.priority,
            "status": t.status,
            "parent_id": t.parent_id,
            "duration": t.duration,
            "created_at": t.created_at,
            "match_score": score
        })
    
    # sort by highest score first
    results.sort(key=lambda x: x["match_score"], reverse=True)
    return results

# --- Simulation & Concurrency ---

def run_task_simulation(db: Session, workers: int):
    # simulates running tasks in parallel using a thread pool
    tasks = db.query(Task).all()
    if not tasks:
        return {"message": "No tasks to simulate"}

    logs = []
    
    def simulate_one(t):
        # time to wait = duration divided by 10 (as per requirements)
        wait_seconds = (t.duration or 0) / 10.0
        start_at = datetime.now()
        
        # log to console so we can see it working
        print(f"Starting execution for task {t.id}...")
        time.sleep(wait_seconds)
        print(f"Finished task {t.id}")
        
        end_at = datetime.now()
        
        return {
            "task_id": t.id,
            "task_name": t.name,
            "wait_time": wait_seconds,
            "start_time": start_at.strftime("%H:%M:%S"),
            "end_time": end_at.strftime("%H:%M:%S")
        }

    # run the threads
    with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as pool:
        futures = [pool.submit(simulate_one, t) for t in tasks]
        for f in concurrent.futures.as_completed(futures):
            try:
                logs.append(f.result())
            except Exception as e:
                print(f"Simulation error: {e}")

    return {
        "status": "Simulation Complete",
        "concurrency_used": workers,
        "results": logs
    }
