import http.client
import json
from pathlib import Path
import subprocess
import threading
import unittest

import numpy as np
from local_speech import LocalServer
from sign_model import SignModel, prepare, decision, MAX_BYTES

ROOT = Path(__file__).resolve().parent


class TestSign(unittest.TestCase):
    def test_bad_data(self):
        for raw in (b'', bytes(MAX_BYTES+1), bytes(2161),
                    np.full(540,np.nan,dtype='<f4').tobytes()):
            with self.assertRaises(ValueError):
                prepare(raw)
        self.assertIsNone(prepare(bytes(2160)))

    def test_ambiguous(self):
        for top in (.3, .84, .86, np.nan):
            self.assertIsNone(decision(np.r_[top,1-top,np.zeros(261)],range(263)))
        self.assertEqual(decision(np.r_[.95,.05,np.zeros(261)],range(263)),0)

    @unittest.skipUnless((ROOT/'models/include_lstm.zip').exists(),'local weights absent')
    def test_real_weights(self):
        raw=subprocess.check_output(['node','tests/sign.mjs','--clip'],cwd=ROOT)
        model=SignModel(ROOT/'models')
        clip=prepare(raw)
        self.assertEqual(clip.shape,(22,54))
        np.testing.assert_allclose(clip[0,[3,4]],[-.5,.5],atol=1e-5)
        self.assertIsNone(prepare(raw[:216]*22))
        self.assertIsNone(model.recognize(raw))
        with LocalServer(None) as server:
            server.sign_model=model
            thread=threading.Thread(target=server.serve_forever,daemon=True)
            thread.start()
            try:
                for origin,payload,code in [('https://example.org',raw,403),
                                            ('http://'+server.host,raw,200),
                                            ('http://'+server.host,bytes(MAX_BYTES+2),413)]:
                    with_connection=http.client.HTTPConnection(server.host,timeout=5)
                    with_connection.request('POST','/sign',payload,
                        {'Origin':origin,'Content-Type':'application/octet-stream'})
                    response=with_connection.getresponse()
                    self.assertEqual(response.status,code)
                    if code==200:
                        self.assertEqual(json.load(response),{'label':None})
                    with_connection.close()
            finally:
                server.shutdown()

class TestScoring(unittest.TestCase):
    def test_denominators(self):
        from benchmark_signs import evaluate
        refs = [('a','Friend'),('b','Friend'),('c','?'),('d','?')]
        results = {'a':'Friend','c':'Friend'}
        self.assertEqual(evaluate(refs,['Friend'],results.get),
                         dict(known=2, correct=1, rejected_known=1, unknown=2, false_accept=1))
