"""Local factory illustration backed by the actual Python simulation."""
import argparse,json,tempfile
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse,parse_qs
from inspection_system.camera import SyntheticCamera
from inspection_system.detector import RedDefectDetector
from inspection_system.eventlog import JsonlLogger
from inspection_system.health import HealthMonitor
from inspection_system.pipeline import DeploymentPipeline
from inspection_system.plc import SimulatedPLC,TransientPLCError
class OfflinePLC(SimulatedPLC):
    def send(self,command,correlation_id):raise TransientPLCError('Simulated PLC disconnect')
def run_scenario(mode):
    if mode not in {'baseline','plc_disconnected','threshold_high'}:raise ValueError('Unknown scenario')
    with tempfile.TemporaryDirectory() as tmp:
        path=Path(tmp)/'events.jsonl'
        p=DeploymentPipeline(SyntheticCamera(dropout_frames={8},low_light_frames={12},defect_frames={17,18,19,20}),RedDefectDetector(180,60,1000 if mode=='threshold_high' else 80),HealthMonitor(35,2),OfflinePLC() if mode=='plc_disconnected' else SimulatedPLC(fail_first_attempt=True),JsonlLogger(path),2)
        report=p.run(30)
        return {'report':report,'events':[json.loads(x) for x in path.read_text().splitlines()]}
PAGE="""<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Vijay P S — Inspection Lab</title><style>body{background:#080e16;color:#dfeee9;font:16px system-ui;margin:0;padding:5vw}main{max-width:1000px;margin:auto}h1{font-weight:500;font-size:clamp(28px,5vw,52px)}p{color:#9db4b5;line-height:1.7}button{background:#1b342e;color:#bcffdb;border:1px solid #41675b;border-radius:20px;padding:12px 18px;margin:6px;cursor:pointer}svg{width:100%;border:1px solid #2b4544;border-radius:15px;background:#101c27}pre{padding:20px;border:1px solid #2b4544;border-radius:12px;overflow:auto;font-size:12px}#status{color:#a1ffcf}</style><main><p>VIJAY P S / ENGINEERING LAB</p><h1>See the defect. Verify the action.</h1><p>Actual Python pipeline, synthetic RGB frames and simulated PLC. No physical factory equipment is connected.</p><svg viewBox="0 0 1000 320" role="img" aria-label="Illustration of a camera inspecting a conveyor part and sending a PLC reject signal"><defs><pattern id="g" width="30" height="30" patternUnits="userSpaceOnUse"><path d="M30 0H0V30" stroke="#284337" fill="none"/></pattern></defs><rect width="1000" height="320" fill="url(#g)"/><rect x="100" y="166" width="760" height="90" rx="12" fill="#284456"/><path d="M100 192H860M100 224H860" stroke="#8097a1"/><rect x="420" y="180" width="100" height="63" fill="#bdcec2"/><rect id="spot" x="475" y="194" width="23" height="20" fill="#ef867a"/><path d="M475 100L420 178M475 100L520 178" stroke="#a1ffcf" stroke-dasharray="5 8"/><rect x="435" y="60" width="80" height="45" rx="8" fill="#93b4bb"/><circle cx="475" cy="91" r="12" fill="#183542"/><rect x="740" y="70" width="150" height="75" rx="8" fill="#253c45"/><text x="450" y="45" fill="#a1ffcf" font-family="monospace">CAMERA</text><text x="784" y="114" fill="#a1ffcf" font-family="monospace">PLC</text><path d="M515 84H730" stroke="#78cfa8"/><text x="150" y="292" fill="#a2bac5" font-family="monospace">VALIDATE → DETECT → COMMAND → ACKNOWLEDGE → LOG</text></svg><div><button data-mode="baseline">Run baseline</button><button data-mode="plc_disconnected">Disconnect PLC</button><button data-mode="threshold_high">Raise pixel threshold</button></div><p id="status" role="status">Select a scenario.</p><pre id="result">Evidence appears here.</pre><p><a href="https://vijaypsportfolio.vercel.app/" style="color:#a1ffcf">Portfolio</a> · <a href="https://www.linkedin.com/in/vijay-ps-362a66298/" style="color:#a1ffcf">LinkedIn</a></p></main><script>document.querySelectorAll('button').forEach(b=>b.onclick=async()=>{const status=document.querySelector('#status');status.textContent='Running Python pipeline…';try{const r=await fetch('/api/run?mode='+encodeURIComponent(b.dataset.mode));if(!r.ok)throw Error('Scenario failed');const d=await r.json();document.querySelector('#spot').style.display=d.report.defect_frames?'block':'none';status.textContent=d.report.plc_fault_latched?'PLC fault latched: new commands inhibited. Camera recovery cannot clear it.':d.report.reject_commands?'Reject acknowledged once for the defect episode.':'No defect passes the threshold; no reject command.';document.querySelector('#result').textContent=JSON.stringify(d,null,2);}catch(e){status.textContent=e.message;}});</script></html>"""
class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        parsed=urlparse(self.path)
        if parsed.path=='/':body=PAGE.encode();kind='text/html; charset=utf-8';code=200
        elif parsed.path=='/api/run':
            try:body=json.dumps(run_scenario(parse_qs(parsed.query).get('mode',['baseline'])[0])).encode();kind='application/json';code=200
            except ValueError as e:body=json.dumps({'error':str(e)}).encode();kind='application/json';code=400
        else:body=b'Not found';kind='text/plain';code=404
        self.send_response(code);self.send_header('Content-Type',kind);self.send_header('Content-Length',str(len(body)));self.end_headers();self.wfile.write(body)
    def log_message(self,*args):pass
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--port',type=int,default=8081);args=p.parse_args()
    print(f'Open http://127.0.0.1:{args.port}/ — simulation only')
    ThreadingHTTPServer(('127.0.0.1',args.port),Handler).serve_forever()
