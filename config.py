from pathlib import Path


ROOT_DIR = Path(__file__).resolve().parent
DATA_DIR = ROOT_DIR / "data"

APP_TITLE = "ATS Network Intelligence"
APP_SUBTITLE = "Observed GSM degradation across fleet telemetry"
SIGNAL_THRESHOLD = 30
ALGERIA_BOUNDS = {"west": -9.0, "east": 12.0, "south": 18.0, "north": 38.0}

COLORS = {
    "background": "#07111F",
    "surface": "#0D1B2A",
    "surface_raised": "#122337",
    "border": "#20364B",
    "text": "#E8F0F7",
    "muted": "#8FA4B8",
    "cyan": "#42D6E8",
    "blue": "#4D8DFF",
    "amber": "#F2B84B",
    "red": "#F06B68",
}

MAP_CELL_OPTIONS = {
    "Fine · ~11 km": 0.1,
    "Regional · ~28 km": 0.25,
    "Broad · ~56 km": 0.5,
}

MAX_EVENT_CHOICES = 2000
