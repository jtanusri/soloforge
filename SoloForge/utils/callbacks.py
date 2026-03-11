"""CrewAI ↔ Streamlit callback bridge.

Captures agent events and pipes them to Streamlit session state.
Handles the human approval gate via threading.Event.
"""

import threading
from datetime import datetime
from typing import Optional


class StreamlitCrewCallback:
    """Bridges CrewAI execution events to Streamlit session state.

    Usage:
        callback = StreamlitCrewCallback(st.session_state)

        # In Streamlit approval modal:
        callback.resolve_approval(approved=True)
    """

    def __init__(self, session_state):
        self.session_state = session_state
        self.approval_event = threading.Event()

    def on_task_start(self, task_name: str, agent_name: str):
        """Called when a task begins execution."""
        stage_map = {
            "research": "research",
            "proposal": "proposal",
            "invoice": "invoice",
            "analysis": "analysis",
        }
        for key in stage_map:
            if key in task_name.lower():
                self.session_state.pipeline_status[stage_map[key]] = "running"
                break
        self._log(agent_name, f"Starting: {task_name}")

    def on_task_complete(self, task_name: str, agent_name: str, output: str = ""):
        """Called when a task completes successfully."""
        stage_map = {
            "research": "research",
            "proposal": "proposal",
            "invoice": "invoice",
            "analysis": "analysis",
        }
        for key in stage_map:
            if key in task_name.lower():
                self.session_state.pipeline_status[key] = "complete"
                break
        self._log(agent_name, f"Completed: {task_name}")
        if output:
            self._log(agent_name, f"Output preview: {output[:200]}...")

    def on_task_error(self, task_name: str, agent_name: str, error: str):
        """Called when a task fails."""
        for key in self.session_state.pipeline_status:
            if key in task_name.lower():
                self.session_state.pipeline_status[key] = "error"
                break
        self._log(agent_name, f"ERROR in {task_name}: {error}")

    def on_agent_action(self, agent_name: str, action: str, tool_name: str = ""):
        """Called when an agent takes an action (tool use, thinking, etc.)."""
        msg = f"Action: {action}"
        if tool_name:
            msg += f" (tool: {tool_name})"
        self._log(agent_name, msg)

    def on_human_input_requested(self, invoice_data: dict) -> str:
        """Called when the invoice task needs human approval.

        Blocks until the Streamlit UI resolves via resolve_approval().

        Args:
            invoice_data: Dict with invoice details to display

        Returns:
            Approval response string to pass back to CrewAI
        """
        self.session_state.approval_pending = True
        self.session_state.pending_invoice = invoice_data
        self._log("SoloForge", "Human approval requested for invoice. Waiting...")

        # Block until Streamlit UI sets the result
        self.approval_event.wait()
        self.approval_event.clear()

        self.session_state.approval_pending = False
        result = self.session_state.get("approval_result", "Approved. Proceed with sending.")
        self._log("SoloForge", f"Human decision: {result}")
        return result

    def resolve_approval(self, approved: bool, feedback: str = ""):
        """Called by the Streamlit approval modal when user decides.

        Args:
            approved: Whether the invoice was approved
            feedback: Optional rejection feedback
        """
        if approved:
            self.session_state.approval_result = "Approved. Proceed with sending the invoice."
        else:
            self.session_state.approval_result = (
                f"Rejected. Feedback: {feedback or 'No specific feedback provided.'}"
            )
        self.approval_event.set()

    def _log(self, agent: str, message: str):
        """Append a log entry to session state."""
        if "agent_logs" not in self.session_state:
            self.session_state.agent_logs = []

        self.session_state.agent_logs.append({
            "timestamp": datetime.utcnow().strftime("%H:%M:%S"),
            "agent": agent,
            "message": message,
        })
