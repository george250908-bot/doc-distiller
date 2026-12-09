"""Generated smoke test; explicitly opt in before network access."""
import os, sys, importlib.util
_pkg = os.path.dirname(os.path.dirname(__file__))
_spec = importlib.util.spec_from_file_location("docdistiller_client_1", os.path.join(_pkg, "client.py"))
_module = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(_module)
APIClient = _module.APIClient

def test_smoke():
    if os.getenv("DOC_DISTILLER_RUN_SMOKE") != "1":
        import pytest; pytest.skip("Set DOC_DISTILLER_RUN_SMOKE=1 to make live requests")
    result = APIClient(token=os.getenv("API_TOKEN")).repos_get(owner="openai", repo="openai-python")
    assert result is not None
