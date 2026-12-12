# Created and owned by Shoukhin.
import unittest,json,copy,tempfile
from pathlib import Path
from core import run
E=json.loads(Path(__file__).with_name("example.json").read_text())
class Tests(unittest.TestCase):
    def test_plan(self):
        self.assertEqual(run(E)["maximum_payload_bytes"],4096)
    def test_duplicate(self):
        self.assertRaises(ValueError,run,dict(E,lanes=E["lanes"]*2))
    def test_https_required(self):
        d=copy.deepcopy(E);d["lanes"][0]["origin"]="http://example.test";self.assertRaises(ValueError,run,d)
    def test_size(self):
        self.assertRaises(ValueError,run,dict(E,bytes_per_lane=9000000))
    def test_missing_token(self):
        from core import execute;self.assertRaises(ValueError,execute,E,{})
    def test_actual_download_upload(self):
        import threading
        from http.server import HTTPServer,BaseHTTPRequestHandler
        from core import execute
        token="a"*32
        class H(BaseHTTPRequestHandler):
            def log_message(self,*a):pass
            def send_payload(self,b):
                self.send_response(200);self.send_header("Content-Length",str(len(b)));self.end_headers();self.wfile.write(b)
            def do_GET(self):
                if self.path!="/api/download?bytes=4096" or self.headers.get("X-Speedtest-Token")!=token:self.send_error(403);return
                self.send_payload(b"x"*4096)
            def do_POST(self):
                if self.path!="/api/upload" or self.headers.get("X-Speedtest-Token")!=token:self.send_error(403);return
                b=self.rfile.read(int(self.headers["Content-Length"]));self.send_payload(json.dumps({"received":len(b)}).encode())
        srv=HTTPServer(("127.0.0.1",0),H);t=threading.Thread(target=srv.serve_forever,daemon=True);t.start()
        try:
            d=copy.deepcopy(E);d["lanes"][0]["origin"]="http://127.0.0.1:"+str(srv.server_port);env={"SPEEDTEST_TOKEN_A":token}
            for direction in ("download","upload"):
                r=execute(dict(d,direction=direction),env);self.assertTrue(r["all_success"]);self.assertEqual(r["payload_bytes"],4096);self.assertGreater(r["aggregate_mbps"],0)
            self.assertFalse(execute(d,{"SPEEDTEST_TOKEN_A":"b"*32})["all_success"])
        finally:srv.shutdown();srv.server_close();t.join(5)
    def test_source_validation(self):
        d=copy.deepcopy(E);d["lanes"][0]["source_ip"]="invalid";self.assertRaises(ValueError,run,d)
    def test_directions(self):
        self.assertRaises(ValueError,run,dict(E,direction="other"))
