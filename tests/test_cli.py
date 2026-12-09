import subprocess
import sys
import unittest

class CLITest(unittest.TestCase):
    def test_help(self):
        result = subprocess.run([sys.executable, "main.py", "--help"], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0)
        self.assertIn("hands", result.stdout)
        self.assertIn("speech", result.stdout)

    def test_invalid_mode(self):
        result = subprocess.run([sys.executable, "main.py", "invalid"], capture_output=True)
        self.assertNotEqual(result.returncode, 0)

if __name__ == "__main__":
    unittest.main()
