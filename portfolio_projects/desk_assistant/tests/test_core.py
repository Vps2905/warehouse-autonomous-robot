import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from core import Assistant
def test_unknown_range_blocks_navigation():
    a=Assistant();assert a.command('go reception')['operation']=='reject'
def test_clear_range_accepts_map_goal_and_busy_rejects():
    a=Assistant();a.range_update(1.);r=a.command('go reception');assert r['goal']['frame_id']=='map';assert a.command('go dock')['operation']=='reject'
def test_obstacle_cancels_and_stop_clears_goal():
    a=Assistant();a.range_update(1.);a.command('go dock');assert a.range_update(.2)['operation']=='cancel';assert a.state=='BLOCKED';a.command('stop');assert a.goal is None
def test_invalid_range_cancels():
    a=Assistant();a.range_update(1.);a.command('go dock');assert a.range_update(float('nan'))['operation']=='cancel'
def test_unknown_command_cannot_start_motion():
    a=Assistant();a.range_update(1.);assert a.command('fetch confidential files')['operation']=='reject';assert a.state=='IDLE'
