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


class TestGraph(unittest.TestCase):
    def test_optimized_graph_matches_direct_sum(self):
        from slgcn import graph_mix
        rng = np.random.default_rng(23)
        y = rng.normal(size=(7,27,3,8,8)).astype('f')
        a = rng.normal(size=(3,8,27,27)).astype('f')
        expected = np.einsum('tvkcg,kgvw->twcg',y,a).reshape(7,27,64)
        np.testing.assert_allclose(graph_mix(y,a),expected,atol=2e-5)

    def test_kernel_and_stride(self):
        from slgcn import convolution
        rng = np.random.default_rng(45)
        x = rng.normal(size=(15,27,4))
        w = rng.normal(size=(8,4,9))
        bias = rng.normal(size=8)
        padded = np.pad(x,((4,4),(0,0),(0,0)))
        expected = [np.einsum('tvc,oct->vo',padded[t:t+9],w)+bias for t in range(0,15,2)]
        np.testing.assert_allclose(convolution(x,w,bias,2),expected)

    def test_restriction_never_reranks(self):
        from slgcn import pilot_decision
        labels = ['Dog','Child']+['other']*261
        self.assertIsNone(pilot_decision(np.r_[.001,.999,np.zeros(261)],labels))
        self.assertIsNone(pilot_decision(np.r_[.98,.02,np.zeros(261)],labels))
        self.assertEqual(pilot_decision(np.r_[.999,.001,np.zeros(261)],labels),'Dog')

    @unittest.skipUnless((ROOT/'models/include_slgcn.zip').exists(),'local weights absent')
    def test_graph_checkpoint(self):
        from slgcn import GraphModel
        model=GraphModel(ROOT/'models')
        raw=subprocess.check_output(['node','tests/sign.mjs','--clip'],cwd=ROOT)
        probs=model.predict(prepare(raw))
        self.assertEqual(probs.shape,(263,))
        self.assertAlmostEqual(float(probs.sum()),1,places=5)
        self.assertIsNone(model.recognize(raw))


class ModelGuards(unittest.TestCase):
    def test_invalid_probabilities_abstain(self):
        for a, b in [(1.1, -.1), (.99, .1), (.95, 0), (np.inf, 0)]:
            self.assertIsNone(decision(np.r_[a, b, np.zeros(261)], range(263)))

    def test_single_step_matches_time_first_reference(self):
        # At sequence length one, the previous cell and hidden states are zero.
        inputs = np.eye(4, dtype=np.float32)
        weights = (inputs, np.ones((4, 1)), np.zeros(4))
        frames = np.array([[0., 3., 1., 0.], [0., 1., -1., 0.]])
        value = .5 * np.tanh(.5 * np.tanh(1.))
        np.testing.assert_allclose(SignModel.single_step(frames, weights), [[value], [-value]])

    def test_sign_endpoint_without_weights(self):
        from unittest.mock import Mock
        with LocalServer(None) as server:
            thread = threading.Thread(target=server.serve_forever, daemon=True)
            thread.start()
            try:
                def post(data, expected, duplicate_type=False):
                    with_connection = http.client.HTTPConnection(server.host, timeout=3)
                    try:
                        with_connection.putrequest("POST", "/sign")
                        with_connection.putheader("Origin", "http://" + server.host)
                        with_connection.putheader("Content-Length", str(len(data)))
                        with_connection.putheader("Content-Type", "application/octet-stream")
                        if duplicate_type:
                            with_connection.putheader("Content-Type", "text/plain")
                        with_connection.endheaders(data)
                        self.assertEqual(with_connection.getresponse().status, expected)
                    finally:
                        with_connection.close()

                clip = bytes(2160)
                post(clip, 503)
                server.sign_model = Mock()
                server.sign_model.recognize.return_value = None
                post(clip, 403, duplicate_type=True)
                post(clip[:-2], 400)
                post(clip + b'xx', 400)
                post(bytes(MAX_BYTES + 2), 413)
                server.sign_model.recognize.assert_not_called()
                post(clip, 200)
                server.sign_model.recognize.assert_called_once_with(clip)
            finally:
                server.shutdown()
                thread.join()
