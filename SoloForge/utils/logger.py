"""Structured logging utility for SoloForge."""

import logging
import sys
from datetime import datetime


# Agent color mapping for terminal output
AGENT_COLORS = {
    "Lead Research Analyst": "\033[94m",       # Blue
    "Proposal Writer": "\033[92m",              # Green
    "Invoice Manager": "\033[93m",              # Yellow
    "Revenue Analyst": "\033[95m",              # Magenta
    "SoloForge": "\033[96m",                    # Cyan
}
RESET = "\033[0m"


def setup_logger(name: str = "soloforge", level: int = logging.INFO) -> logging.Logger:
    """Create a formatted logger."""
    logger = logging.getLogger(name)
    logger.setLevel(level)

    if not logger.handlers:
        handler = logging.StreamHandler(sys.stdout)
        handler.setLevel(level)
        formatter = logging.Formatter(
            "%(asctime)s | %(name)s | %(levelname)s | %(message)s",
            datefmt="%H:%M:%S",
        )
        handler.setFormatter(formatter)
        logger.addHandler(handler)

    return logger


def agent_log(agent_name: str, message: str) -> dict:
    """Create a structured log entry for agent activity.

    Returns a dict suitable for storing in session state or Snowflake.
    """
    color = AGENT_COLORS.get(agent_name, "\033[97m")
    print(f"{color}[{agent_name}]{RESET} {message}")

    return {
        "timestamp": datetime.utcnow().isoformat(),
        "agent": agent_name,
        "message": message,
    }
