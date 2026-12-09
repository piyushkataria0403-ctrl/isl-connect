import unittest
from static_sign import features, predict

A = [[i, i%3, 0] for i in range(21)]
B = [[i%3, i, 0] for i in range(21)]
class StaticSignTests(unittest.TestCase):
    def test_translation_scale(self):
        self.assertEqual(features(A), features([[2*x+4,2*y+7,2*z+1] for x,y,z in A]))
    def test_match(self):
        self.assertEqual(predict(A,[{"label":"a","points":A},{"label":"b","points":B}]),"a")
    def test_ambiguous(self):
        self.assertIsNone(predict(A,[{"label":"a","points":A},{"label":"b","points":A}]))
    def test_empty(self):
        self.assertIsNone(predict(A,[]))
    def test_invalid(self):
        with self.assertRaises(ValueError): features([[0,0,0]]*21)
