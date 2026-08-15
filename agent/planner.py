import time
import logging
from enum import Enum
from typing import List, Dict, Any, Optional, Callable
from pydantic import BaseModel, Field

logger = logging.getLogger("MAGNUS.Planner")

class SystemState(str, Enum):
    IDLE = "IDLE"
    LISTENING = "LISTENING"
    THINKING = "THINKING"
    EXECUTING = "EXECUTING"
    SPEAKING = "SPEAKING"
    WAITING_FOR_CONFIRMATION = "WAITING_FOR_CONFIRMATION"
    ERROR = "ERROR"

class TaskStep(BaseModel):
    id: int
    title: str
    tool: Optional[str] = None
    status: str = "pending" # "pending", "in_progress", "completed", "failed", "skipped"
    details: Optional[str] = None

class TaskPlan(BaseModel):
    goal: str
    steps: List[TaskStep] = Field(default_factory=list)
    current_step_index: int = 0
    is_completed: bool = False

class TaskPlanner:
    """Coordinates state transitions, multi-step task plans, and observer notifications."""
    
    def __init__(self):
        self.current_state: SystemState = SystemState.IDLE
        self.current_plan: Optional[TaskPlan] = None
        self.state_listeners: List[Callable[[SystemState, Optional[str]], None]] = []

    def add_state_listener(self, listener: Callable[[SystemState, Optional[str]], None]):
        self.state_listeners.append(listener)

    def set_state(self, new_state: SystemState, status_message: Optional[str] = None):
        """Transition system to a new state and notify registered listeners (UI, voice, logs)."""
        old_state = self.current_state
        self.current_state = new_state
        logger.debug(f"State transition: {old_state.value} -> {new_state.value} ({status_message or ''})")
        for listener in self.state_listeners:
            try:
                listener(new_state, status_message)
            except Exception as e:
                logger.error(f"Error in state listener: {e}")

    def create_plan(self, goal: str, raw_steps: List[Dict[str, Any]]) -> TaskPlan:
        steps = []
        for idx, s in enumerate(raw_steps):
            steps.append(TaskStep(
                id=idx + 1,
                title=s.get("title", f"Step {idx + 1}"),
                tool=s.get("tool"),
                status="pending"
            ))
        self.current_plan = TaskPlan(goal=goal, steps=steps)
        return self.current_plan

    def start_step(self, step_index: int, description: Optional[str] = None):
        if self.current_plan and 0 <= step_index < len(self.current_plan.steps):
            self.current_plan.current_step_index = step_index
            step = self.current_plan.steps[step_index]
            step.status = "in_progress"
            if description:
                step.details = description
            self.set_state(SystemState.EXECUTING, f"Executing: {step.title}")

    def complete_step(self, step_index: int, details: Optional[str] = None):
        if self.current_plan and 0 <= step_index < len(self.current_plan.steps):
            step = self.current_plan.steps[step_index]
            step.status = "completed"
            if details:
                step.details = details
            if step_index == len(self.current_plan.steps) - 1:
                self.current_plan.is_completed = True

    def fail_step(self, step_index: int, error_msg: str):
        if self.current_plan and 0 <= step_index < len(self.current_plan.steps):
            step = self.current_plan.steps[step_index]
            step.status = "failed"
            step.details = error_msg
            self.set_state(SystemState.ERROR, error_msg)

    def reset_plan(self):
        self.current_plan = None
        self.set_state(SystemState.IDLE, "Ready.")
