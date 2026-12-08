from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'routex'))
from new_game_capture_support import launch_profile as validate

def launch_profile(launch):return validate(launch,644)
