"""Discover the repository-only evaluation tests in existing CI."""
import importlib.util
from pathlib import Path

path = Path(__file__).resolve().parents[1] / "evaluation/tests/test_ledger.py"
spec = importlib.util.spec_from_file_location("evaluation_ledger_tests", path)
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)
LedgerTests = module.LedgerTests
