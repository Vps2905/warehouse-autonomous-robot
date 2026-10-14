import json
import tempfile
import unittest
from pathlib import Path
from inspection_system.camera import SyntheticCamera
from inspection_system.detector import RedDefectDetector
from inspection_system.eventlog import JsonlLogger
from inspection_system.health import HealthMonitor
from inspection_system.pipeline import DeploymentPipeline
from inspection_system.plc import SimulatedPLC,TransientPLCError
class DisconnectThenRecover(SimulatedPLC):
    calls=0
    def send(self,command,correlation_id):
        self.calls+=1
        if self.calls<=3:raise TransientPLCError('Disconnected')
        super().send(command,correlation_id)
class FaultTests(unittest.TestCase):
    def test_new_episode_and_camera_health_do_not_clear_latch(self):
        with tempfile.TemporaryDirectory() as tmp:
            plc=DisconnectThenRecover();path=Path(tmp)/'events.jsonl'
            p=DeploymentPipeline(SyntheticCamera(defect_frames={0,2,3}),RedDefectDetector(180,60,80),HealthMonitor(35,2),plc,JsonlLogger(path),2)
            report=p.run(4)
            self.assertTrue(report['plc_fault_latched']);self.assertEqual(plc.calls,3)
            self.assertEqual(report['plc_retries'],2);self.assertEqual(report['plc_attempt_failures'],3)
            rows=[json.loads(x) for x in path.read_text().splitlines()]
            self.assertEqual([x['state'] for x in rows if x['event']=='inference'],['DEGRADED']*4)
            self.assertTrue(any(x['event']=='plc_command_inhibited' for x in rows))
    def test_command_id_is_idempotent(self):
        plc=SimulatedPLC();plc.send('REJECT_PART','part-a');plc.send('REJECT_PART','part-a')
        self.assertEqual(len(plc.commands),1)
    def test_negative_retry_count_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(ValueError):
                DeploymentPipeline(SyntheticCamera(),RedDefectDetector(180,60,80),HealthMonitor(35,2),SimulatedPLC(),JsonlLogger(Path(tmp)/'e.jsonl'),-1)
