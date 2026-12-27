import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "app"))
from main import verify

IMG = "ghcr.io/subhasis0007/aks-secure-supply-chain:latest"

class TestVerify(unittest.TestCase):
    def test_signed_trusted_admitted(self):
        self.assertEqual(verify(IMG, True)["decision"], "ADMITTED")
    def test_unsigned_denied(self):
        self.assertEqual(verify(IMG, False)["decision"], "DENIED")
    def test_untrusted_registry_denied(self):
        self.assertEqual(verify("docker.io/evil/app:latest", True)["decision"], "DENIED")
    def test_missing_provenance_denied(self):
        self.assertEqual(verify(IMG, True, provenance=False)["decision"], "DENIED")

if __name__ == "__main__":
    unittest.main()
