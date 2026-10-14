import json,threading,unittest
from http.server import ThreadingHTTPServer
from urllib.request import urlopen
from urllib.error import HTTPError
from web_demo import Handler,run_scenario
class WebTests(unittest.TestCase):
    def test_scenarios_call_actual_pipeline(self):
        base=run_scenario('baseline')['report'];assert base['frames_processed']==28 and base['reject_commands']==1
        fault=run_scenario('plc_disconnected')['report'];assert fault['plc_fault_latched'] and fault['plc_retries']==2
        high=run_scenario('threshold_high')['report'];assert high['defect_frames']==0 and high['reject_commands']==0
    def test_http_page_api_and_unknown_mode(self):
        server=ThreadingHTTPServer(('127.0.0.1',0),Handler);thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start();url=f'http://127.0.0.1:{server.server_port}'
        try:
            with urlopen(url) as r:self.assertIn(b'Inspection Lab',r.read())
            with urlopen(url+'/api/run?mode=plc_disconnected') as r:self.assertTrue(json.load(r)['report']['plc_fault_latched'])
            with self.assertRaises(HTTPError):urlopen(url+'/api/run?mode=unrecognized')
        finally:server.shutdown();server.server_close();thread.join()
