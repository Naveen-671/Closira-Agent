import os

def load_sop() -> str:
    """Loads the SOP text from the file."""
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    sop_path = os.path.join(base_dir, "sop_data", "bloom_aesthetics.txt")
    
    with open(sop_path, "r", encoding="utf-8") as f:
        return f.read()
