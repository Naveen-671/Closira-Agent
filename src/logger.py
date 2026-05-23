import os
import json
import logging
from datetime import datetime

def setup_logger():
    """Sets up a file logger for escalation events."""
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    log_dir = os.path.join(base_dir, "logs")
    os.makedirs(log_dir, exist_ok=True)

    log_file = os.path.join(log_dir, "escalations.log")

    logger = logging.getLogger("closira.escalation")
    logger.setLevel(logging.INFO)

    # Prevent duplicate handlers if called multiple times
    if not logger.handlers:
        file_handler = logging.FileHandler(log_file, encoding="utf-8")
        file_handler.setLevel(logging.INFO)
        formatter = logging.Formatter("%(asctime)s | %(levelname)s | %(message)s")
        file_handler.setFormatter(formatter)
        logger.addHandler(file_handler)

    return logger


escalation_logger = setup_logger()


def log_escalation(reason: str, thread_id: str, customer_message: str = ""):
    """Logs an escalation event to the escalation log file.

    Args:
        reason: The reason the escalation was triggered.
        thread_id: The conversation thread ID for traceability.
        customer_message: The customer's message that triggered the escalation.
    """
    log_entry = {
        "timestamp": datetime.utcnow().isoformat(),
        "thread_id": thread_id,
        "reason": reason,
        "trigger_message": customer_message,
    }
    escalation_logger.info(json.dumps(log_entry))
