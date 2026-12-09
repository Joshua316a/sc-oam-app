"""Extraction job request API tests — regression tests for
NameError / missing-field bugs in request_extraction().

These tests exercise the full POST /api/agents/{agent_id}/extract
endpoint through FastAPI's TestClient, which will surface:

  * NameError (undefined variables like build_number) → HTTP 500
  * ValueError (missing Pydantic model fields like validate_correct) → HTTP 500
  * Validation errors (phase ordering) → HTTP 400
  * Missing agent → HTTP 404

Run with:
    pytest -v tests/api/test_extraction_requests.py
"""

from fastapi.testclient import TestClient
import pytest

from app import app
from api.routes.agents import AgentInfo, _agents, _agents_lock
from api.routes.agents import ExtractionJobInfo


# --- Fixture: TestClient ---

@pytest.fixture(scope="module")
def client():
    """FastAPI TestClient instance (module-scoped, session-wide)."""
    return TestClient(app)


# --- Fixture: Register test agent in _agents ---

@pytest.fixture(autouse=True)
def register_test_agent(client):
    """Register the test agent in _agents so extraction requests can proceed
    past the agent-existence check."""
    agent_info = AgentInfo(
        agent_id=TEST_AGENT_ID,
        agent_type="gameagnt",
        agent_role="extraction",
        deploy_env="qa",
        host="127.0.0.1",
        port=8000,
        version="0.1.0",
        status="running",
        capabilities=["game-environment-discovery", "extraction-pipeline"],
        metadata={},
        registered_at=1796724335.0,
        last_heartbeat=1796724335.0,
        machine_id="test-machine-id",
    )
    with _agents_lock:
        _agents[TEST_AGENT_ID] = agent_info
    yield
    # Cleanup
    with _agents_lock:
        _agents.pop(TEST_AGENT_ID, None)


# --- Test agent ID (matches what Game Agent registers) ---

TEST_AGENT_ID = "gameagnt-eb911db1-0b67-52aa-affe-83f90aed722d"


# --- P0: Basic extraction request (catches NameError, missing fields) ---

def test_request_extraction_basic(client):
    """POST /api/agents/{agent_id}/extract returns 200 with all expected fields.

    Regression test: this will 500 if any referenced variable is undefined
    (NameError) or if the Pydantic model is missing a field being set
    (ValueError on setattr).
    """
    payload = {
        "environment": "LIVE",
        "build_number": 12913470,
        "force": False,
        "phase_config": {
            "phase_0_dcb": True,
            "phase_1_metadata": True,
            "phase_2_content": False,
        },
        "resume_from_completed": False,
    }
    response = client.post(
        f"/api/agents/{TEST_AGENT_ID}/extract",
        json=payload,
    )
    assert response.status_code == 200, f"Extract failed: {response.text}"
    data = response.json()

    # Verify all expected top-level fields are present
    assert data["status"] == "accepted"
    assert "job_id" in data
    assert data["agent_id"] == TEST_AGENT_ID
    assert data["environment"] == "LIVE"
    assert data["build_number"] == 12913470
    assert "pause_at_transition" in data
    assert "phase_config" in data
    assert "completed_phases" in data
    assert "validate_correct" in data
    assert "database_exists" in data
    assert "message" in data

    # Verify phase_config contents
    pc = data["phase_config"]
    assert pc["phase_0_dcb"] is True
    assert pc["phase_1_metadata"] is True
    assert pc["phase_2_content"] is False

    # Verify validate_correct contents - only enabled phases should be present
    vc = data["validate_correct"]
    assert "phase_0_dcb" in vc
    assert "phase_1_metadata" in vc
    # phase_2_content is False in this request, so it shouldn't be in validate_correct
    assert "phase_2_content" not in vc


# --- P0: Missing agent returns 404 ---

def test_request_extraction_missing_agent(client):
    """POST to nonexistent agent returns 404."""
    payload = {
        "environment": "LIVE",
        "build_number": 12913470,
        "force": False,
    }
    response = client.post(
        "/api/agents/nonexistent-agent-id/extract",
        json=payload,
    )
    assert response.status_code == 404


# --- P0: Phase ordering validation (phase_2 requires phase_0 + phase_1) ---

def test_request_extraction_phase_2_requires_phase_0(client):
    """phase_2_content without phase_0_dcb returns 400."""
    payload = {
        "environment": "LIVE",
        "build_number": 12913470,
        "force": False,
        "phase_config": {
            "phase_0_dcb": False,
            "phase_1_metadata": True,
            "phase_2_content": True,
        },
    }
    response = client.post(
        f"/api/agents/{TEST_AGENT_ID}/extract",
        json=payload,
    )
    assert response.status_code == 400
    assert "phase_0_dcb" in response.json()["detail"].lower()


def test_request_extraction_phase_2_requires_phase_1(client):
    """phase_2_content without phase_1_metadata returns 400."""
    payload = {
        "environment": "LIVE",
        "build_number": 12913470,
        "force": False,
        "phase_config": {
            "phase_0_dcb": True,
            "phase_1_metadata": False,
            "phase_2_content": True,
        },
    }
    response = client.post(
        f"/api/agents/{TEST_AGENT_ID}/extract",
        json=payload,
    )
    assert response.status_code == 400
    assert "phase_1_metadata" in response.json()["detail"].lower()


# --- P0: Auto-enable dependencies when checking a higher phase ---

def test_request_extraction_auto_enables_phase_0(client):
    """Checking phase_1 without phase_0 returns 400 (invalid combination)."""
    payload = {
        "environment": "LIVE",
        "build_number": 12913470,
        "force": False,
        "phase_config": {
            "phase_0_dcb": False,
            "phase_1_metadata": True,
            "phase_2_content": False,
        },
    }
    response = client.post(
        f"/api/agents/{TEST_AGENT_ID}/extract",
        json=payload,
    )
    assert response.status_code == 400, f"Expected 400: {response.text}"
    data = response.json()
    assert "phase_0_dcb" in data["detail"].lower()


def test_request_extraction_auto_enables_phase_0_and_1(client):
    """Checking phase_2 without phase_0/phase_1 returns 400 (invalid combination)."""
    payload = {
        "environment": "LIVE",
        "build_number": 12913470,
        "force": False,
        "phase_config": {
            "phase_0_dcb": False,
            "phase_1_metadata": False,
            "phase_2_content": True,
        },
    }
    response = client.post(
        f"/api/agents/{TEST_AGENT_ID}/extract",
        json=payload,
    )
    assert response.status_code == 400, f"Expected 400: {response.text}"
    data = response.json()
    assert "phase_0_dcb" in data["detail"].lower()


# --- P0: Content filter passes through ---

def test_request_extraction_content_filter(client):
    """content_filter is echoed back in the response."""
    payload = {
        "environment": "LIVE",
        "build_number": 12913470,
        "force": False,
        "phase_config": {
            "phase_0_dcb": True,
            "phase_1_metadata": True,
            "phase_2_content": True,
        },
        "content_filter": {
            "sub_phases": [
                {
                    "name": "Vehicles - Models",
                    "enabled": True,
                    "path_patterns": ["*/Vehicles/*/*.cgf"],
                    "record_types": [],
                }
            ]
        },
    }
    response = client.post(
        f"/api/agents/{TEST_AGENT_ID}/extract",
        json=payload,
    )
    assert response.status_code == 200, f"Extract failed: {response.text}"
    data = response.json()
    cf = data["content_filter"]
    assert "sub_phases" in cf
    assert len(cf["sub_phases"]) == 1
    assert cf["sub_phases"][0]["name"] == "Vehicles - Models"
    assert cf["sub_phases"][0]["enabled"] is True


# --- P1: ExtractionJobInfo model has all expected fields ---

def test_extraction_job_info_model_fields(client):
    """Verify ExtractionJobInfo Pydantic model has all fields that
    request_extraction sets on it. This catches field name mismatches
    between the route code and the model definition.

    Regression test for: ValueError '"ExtractionJobInfo" object has no
    field "validate_correct"'
    """
    from api.routes.agents import ExtractionJobInfo

    required_fields = {
        "job_id",
        "agent_id",
        "agent_type",
        "environment",
        "build_number",
        "status",
        "requested_by",
        "requested_at",
        "started_at",
        "completed_at",
        "error_message",
        "progress",
        "current_phase",
        "files_processed",
        "total_files",
        "databases_created",
        "record_counts",
        "pause_at_transition",
        "phase_config",
        "completed_phases",
        "content_filter",
        "validate_correct",
    }

    model_fields = set(ExtractionJobInfo.model_fields.keys())
    missing = required_fields - model_fields
    extra = model_fields - required_fields

    assert not missing, f"Missing fields on ExtractionJobInfo: {missing}"
    # Extra fields are OK (e.g., inherited from BaseModel), but log them
    if extra:
        print(f"Note: extra fields on ExtractionJobInfo: {extra}")


# --- P1: Job can be retrieved after creation ---

def test_get_extraction_job_after_create(client):
    """POST /extract then GET /jobs/{job_id} returns the job with all fields."""
    payload = {
        "environment": "OLD",
        "build_number": 12248363,
        "force": False,
        "phase_config": {
            "phase_0_dcb": True,
            "phase_1_metadata": True,
            "phase_2_content": False,
        },
    }
    create_resp = client.post(
        f"/api/agents/{TEST_AGENT_ID}/extract",
        json=payload,
    )
    assert create_resp.status_code == 200, f"Create failed: {create_resp.text}"
    job_id = create_resp.json()["job_id"]

    # Retrieve the job
    get_resp = client.get(f"/api/agents/jobs/{job_id}")
    assert get_resp.status_code == 200, f"Get failed: {get_resp.text}"
    job = get_resp.json()
    assert job["job_id"] == job_id
    assert job["agent_id"] == TEST_AGENT_ID
    assert job["status"] == "pending"
    assert job["environment"] == "OLD"
    assert job["build_number"] == 12248363
    assert "phase_config" in job
    assert "validate_correct" in job
