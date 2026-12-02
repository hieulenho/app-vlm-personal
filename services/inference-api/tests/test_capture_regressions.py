"""Offline regressions: no models, GPU, camera, or application server required."""
import ast
import base64
import io
import json
import os
from pathlib import Path
import sys
import threading
import time
import types
import unittest
from unittest.mock import patch
from urllib.error import HTTPError

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

def definitions(path, names, namespace):
    tree = ast.parse(path.read_text(encoding='utf-8'))
    nodes = [n for n in tree.body if isinstance(n, (ast.ClassDef, ast.FunctionDef)) and n.name in names]
    for node in nodes:
        if isinstance(node, ast.FunctionDef):
            node.decorator_list = []
    module = ast.Module(body=[ast.ImportFrom(module='__future__', names=[ast.alias(name='annotations')], level=0), *nodes], type_ignores=[])
    exec(compile(ast.fix_missing_locations(module), str(path), 'exec'), namespace)
    return namespace

class CaptureTests(unittest.TestCase):
    def setUp(self):
        ns = dict(threading=threading, time=time, os=os, base64=base64)
        self.cls = definitions(ROOT/'app/models/vlm_tracker.py', ['DirectCaptureManager'], ns)['DirectCaptureManager']
        self.manager = self.cls()

    def test_running_error_and_stale_results_are_visible(self):
        m=self.manager; m.running=True; m.updated_at=time.monotonic(); m.latest_result={'success':True,'detections':[1],'all_tracks':[1]}; m.latest_jpeg=b'frame'
        self.assertEqual(m.snapshot(True)['frame_jpeg'], base64.b64encode(b'frame').decode())
        m.error='inference failed'
        state=m.snapshot(); self.assertFalse(state['success']); self.assertTrue(state['running']); self.assertEqual(state['error'],'inference failed'); self.assertEqual(state['detections'],[])
        m.error=None; m.updated_at-=4
        self.assertTrue(m.snapshot()['stale'])
        m.updated_at=time.monotonic()
        self.assertTrue(m.snapshot()['success'])

    def test_blocked_worker_cannot_be_replaced(self):
        class Blocked:
            def is_alive(self): return True
            def join(self, timeout): pass
        m=self.manager; old=m.thread=Blocked()
        with self.assertRaisesRegex(RuntimeError,'still stopping'): m.start(0,'vlm',False,None)
        self.assertIs(m.thread,old); self.assertTrue(m.stop_event.is_set()); self.assertFalse(m.running)

    def test_stop_does_not_join_under_publication_lock(self):
        m=self.manager; m.running=True
        def worker():
            m.stop_event.wait()
            with m.lock: pass
        m.thread=threading.Thread(target=worker); m.thread.start()
        self.assertTrue(m.stop())

    def test_loop_error_recovery_and_atomic_publication(self):
        m=self.manager; states=[]
        class Cap:
            def read(self):
                states.append(m.snapshot(True))
                if len(states)==4: m.stop_event.set()
                return True, len(states)
            def release(self): pass
        class Detector:
            def detect_objects(self, frame):
                if frame==1: raise ValueError('bad inference')
                return []
        m._open_hardware_capture=lambda *a:(Cap(),None)
        m._loop.__globals__['cv2']=types.SimpleNamespace(IMWRITE_JPEG_QUALITY=1,imencode=lambda *a:(True,types.SimpleNamespace(tobytes=lambda: str(a[1]).encode())))
        m.running=True; m._loop(0,'x',False,lambda *a:Detector(),1,1,1)
        self.assertEqual(states[1]['error'],'bad inference')
        self.assertEqual(states[2]['error'],None)
        self.assertEqual(states[2]['frame_id'],2)
        self.assertEqual(base64.b64decode(states[2]['frame_jpeg']),b'2')
        self.assertEqual(m.latest_result['frame_id'],3)

    def test_open_failure_exposed(self):
        m=self.manager; m._open_hardware_capture=lambda *a:(None,None); m.running=True
        m._loop(0,'x',False,None,1,1,1)
        self.assertFalse(m.running); self.assertIn('capture',m.snapshot()['error'])

class SemanticTests(unittest.TestCase):
    def test_label_job_is_parseable_and_preserves_revision(self):
        import tempfile
        from services.inference_config import profile_for_request
        ns=dict(time=time,json=json,threading=threading,os=os,Path=Path,uuid=__import__('uuid'),SCHEMA_VERSION='test',decode_frame=lambda x:x,
                _lock=threading.RLock(),_choices=lambda x:{},_prompt=lambda *a:'test',
                profile_for_request=profile_for_request)
        class Session:
            def run(self, job):
                self.job=job
                return dict(answer='test')
        session=Session(); ns['_ensure_session']=lambda *a:session
        ns['HTTPException']=RuntimeError
        definitions(ROOT/'services/semantic_service.py', ['label','_parse_result','_provenance'], ns)
        compact=types.ModuleType('integration.compact_labels')
        compact.expand_answers=lambda *a:dict(batches=[dict(answer=json.dumps(dict(track_predictions=[dict(class_label='car',fine_label='sedan',confidence=.99,fine_confidence=.99)])))])
        cv=types.ModuleType('cv2'); cv.imwrite=lambda *a:True
        with tempfile.TemporaryDirectory() as directory, patch.dict(os.environ, SPLIT_RUNTIME_DIR=directory), patch.dict(sys.modules, {'cv2':cv,'integration.compact_labels':compact}):
            result=ns['label'](dict(track_id=7,frame_id=42,label_revision=3,image='x',semantic_task={'unknown_threshold':.75}))
        self.assertEqual(result['frame_id'],42); self.assertEqual(result['evidence_frames'],[42]); self.assertEqual(result['label_revision'],3); self.assertTrue(result['accepted'])

class TransportTests(unittest.TestCase):
    def test_canonical_post_and_bounded_redirect_diagnostic(self):
        ns={}
        exec(compile((ROOT/'services/split_client.py').read_text(), 'split_client.py','exec'),ns)
        calls=[]
        def fail(req, timeout):
            calls.append(req)
            raise HTTPError(req.full_url,307,'redirect',{'Location':'http://other/target'},io.BytesIO(b'x'*5000))
        with patch.object(ns['_post_opener'],'open',side_effect=fail):
            with self.assertRaises(ns['SplitServiceError']) as error: ns['post_json']('http://service/v1/label/',{})
        self.assertEqual(calls[0].full_url,'http://service/v1/label'); self.assertIn('HTTP 307',str(error.exception)); self.assertIn('http://other/target',str(error.exception)); self.assertLess(len(str(error.exception)),2300)
        self.assertIsNone(ns['_NoRedirect']().redirect_request(None,None,307,'',{},'http://other'))

if __name__=='__main__': unittest.main(verbosity=2)


class SemanticGenerationTests(unittest.TestCase):
    def test_reset_during_result_resolution_cannot_publish_or_clear_new_pending(self):
        ns = dict(threading=threading, time=time)
        cls = definitions(ROOT/'services/gateway.py', ['SplitVlmRealtimeEngine'], ns)['SplitVlmRealtimeEngine']
        engine = cls.__new__(cls)
        engine.lock = threading.RLock()
        engine.generation = 1
        engine.semantic_cache = {}
        engine.pending = {7}
        engine.last_worker_status = 'processing'
        class ResetFuture:
            def result(self):
                engine.generation = 2
                return {'accepted': True}
        engine._semantic_done(7, 1, ResetFuture(), 1)
        self.assertEqual(engine.semantic_cache, {})
        self.assertEqual(engine.pending, {7})
        self.assertEqual(engine.last_worker_status, 'processing')
