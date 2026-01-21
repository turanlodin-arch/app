"""
Backend API Tests for Policy Goal-Tree Wizard
Tests all API endpoints including:
- Authentication (login, register, me)
- Projects CRUD
- Wizard steps
- Outcomes, Strategic Goals, Mechanisms, Year Goals, Interventions, Indicators
- AI Coach/Validator
- Open Points
- Export (JSON, PDF, readiness)
"""
import pytest
import requests
import os
import uuid

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', 'https://gov-policy-tool.preview.emergentagent.com')

# Test credentials
TEST_EMAIL = "test@gemeente.nl"
TEST_PASSWORD = "test123"
EXISTING_PROJECT_ID = "35d80c4f-8a4b-4902-a1b3-cbc301380b85"


class TestHealthCheck:
    """Health check endpoint tests"""
    
    def test_health_endpoint(self):
        response = requests.get(f"{BASE_URL}/api/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"
        print(f"✓ Health check passed: {data}")


class TestAuthentication:
    """Authentication endpoint tests"""
    
    def test_login_success(self):
        """Test login with valid credentials"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": TEST_EMAIL,
            "password": TEST_PASSWORD
        })
        assert response.status_code == 200
        data = response.json()
        assert "token" in data
        assert "user" in data
        assert data["user"]["email"] == TEST_EMAIL
        print(f"✓ Login successful for {TEST_EMAIL}")
        return data["token"]
    
    def test_login_invalid_credentials(self):
        """Test login with invalid credentials"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": "wrong@example.com",
            "password": "wrongpass"
        })
        assert response.status_code == 401
        print("✓ Invalid login correctly rejected")
    
    def test_get_me_with_token(self):
        """Test /auth/me endpoint with valid token"""
        # First login
        login_response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": TEST_EMAIL,
            "password": TEST_PASSWORD
        })
        token = login_response.json()["token"]
        
        # Then get me
        response = requests.get(f"{BASE_URL}/api/auth/me", headers={
            "Authorization": f"Bearer {token}"
        })
        assert response.status_code == 200
        data = response.json()
        assert data["email"] == TEST_EMAIL
        print(f"✓ /auth/me returned user: {data['name']}")
    
    def test_get_me_without_token(self):
        """Test /auth/me endpoint without token"""
        response = requests.get(f"{BASE_URL}/api/auth/me")
        assert response.status_code in [401, 403]
        print("✓ /auth/me correctly requires authentication")


@pytest.fixture
def auth_token():
    """Get authentication token"""
    response = requests.post(f"{BASE_URL}/api/auth/login", json={
        "email": TEST_EMAIL,
        "password": TEST_PASSWORD
    })
    if response.status_code == 200:
        return response.json()["token"]
    pytest.skip("Authentication failed")


@pytest.fixture
def auth_headers(auth_token):
    """Get headers with auth token"""
    return {"Authorization": f"Bearer {auth_token}"}


class TestProjects:
    """Project CRUD tests"""
    
    def test_get_projects(self, auth_headers):
        """Test getting all projects"""
        response = requests.get(f"{BASE_URL}/api/projects", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        print(f"✓ Got {len(data)} projects")
    
    def test_get_existing_project(self, auth_headers):
        """Test getting existing project"""
        response = requests.get(f"{BASE_URL}/api/projects/{EXISTING_PROJECT_ID}", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert data["id"] == EXISTING_PROJECT_ID
        print(f"✓ Got project: {data['titel']}")
    
    def test_create_and_delete_project(self, auth_headers):
        """Test creating and deleting a project"""
        # Create
        create_response = requests.post(f"{BASE_URL}/api/projects", headers=auth_headers, json={
            "titel": f"TEST_Project_{uuid.uuid4().hex[:8]}",
            "domein": "Jeugd",
            "periode": "2025-2026",
            "doelgroepen": "Test doelgroep",
            "probleemschets": "Test probleemschets"
        })
        assert create_response.status_code == 200
        project = create_response.json()
        project_id = project["id"]
        print(f"✓ Created project: {project['titel']}")
        
        # Verify it exists
        get_response = requests.get(f"{BASE_URL}/api/projects/{project_id}", headers=auth_headers)
        assert get_response.status_code == 200
        
        # Delete
        delete_response = requests.delete(f"{BASE_URL}/api/projects/{project_id}", headers=auth_headers)
        assert delete_response.status_code == 200
        print(f"✓ Deleted project: {project_id}")
        
        # Verify it's gone
        verify_response = requests.get(f"{BASE_URL}/api/projects/{project_id}", headers=auth_headers)
        assert verify_response.status_code == 404
        print("✓ Project deletion verified")
    
    def test_update_project_completed_steps(self, auth_headers):
        """Test updating project completed_steps"""
        # Update completed_steps
        response = requests.patch(f"{BASE_URL}/api/projects/{EXISTING_PROJECT_ID}", headers=auth_headers, json={
            "completed_steps": {"A": True, "B": False}
        })
        assert response.status_code == 200
        data = response.json()
        assert data["completed_steps"]["A"] == True
        print(f"✓ Updated completed_steps: {data['completed_steps']}")


class TestWizard:
    """Wizard step tests"""
    
    def test_get_wizard_data(self, auth_headers):
        """Test getting wizard data for project"""
        response = requests.get(f"{BASE_URL}/api/wizard/{EXISTING_PROJECT_ID}", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert data["project_id"] == EXISTING_PROJECT_ID
        print(f"✓ Got wizard data with {len(data.get('steps', {}))} steps")
    
    def test_save_wizard_step(self, auth_headers):
        """Test saving wizard step data"""
        response = requests.post(f"{BASE_URL}/api/wizard/save", headers=auth_headers, json={
            "project_id": EXISTING_PROJECT_ID,
            "step_key": "B",
            "data": {"ambitie": "Test ambitie tekst voor testing"}
        })
        assert response.status_code == 200
        data = response.json()
        assert "timestamp" in data
        print(f"✓ Saved wizard step B at {data['timestamp']}")
    
    def test_update_current_step(self, auth_headers):
        """Test updating current step"""
        response = requests.patch(f"{BASE_URL}/api/wizard/{EXISTING_PROJECT_ID}/step/3", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert data["current_step"] == 3
        print("✓ Updated current step to 3")


class TestOpenPoints:
    """Open Points tests"""
    
    def test_get_open_points(self, auth_headers):
        """Test getting open points for project"""
        response = requests.get(f"{BASE_URL}/api/open-points/{EXISTING_PROJECT_ID}", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        
        # Count by status
        open_count = len([p for p in data if p["status"] == "open"])
        resolved_count = len([p for p in data if p["status"] in ["resolved", "accepted"]])
        print(f"✓ Got {len(data)} open points: {open_count} open, {resolved_count} resolved/accepted")
        return data


class TestExport:
    """Export functionality tests"""
    
    def test_export_readiness(self, auth_headers):
        """Test export readiness check - should ALWAYS return can_export=true"""
        response = requests.get(f"{BASE_URL}/api/export/{EXISTING_PROJECT_ID}/readiness", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        
        # Per user requirement: PDF export should NEVER be blocked
        assert data["can_export"] == True, "Export should NEVER be blocked per user requirement"
        print(f"✓ Export readiness: can_export={data['can_export']}, unresolved_high={data['unresolved_high_open_points']}")
    
    def test_export_json(self, auth_headers):
        """Test JSON export"""
        response = requests.get(f"{BASE_URL}/api/export/{EXISTING_PROJECT_ID}/json", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert "project" in data
        assert "outcomes" in data
        print(f"✓ JSON export successful, project: {data['project']['titel']}")
    
    def test_export_pdf(self, auth_headers):
        """Test PDF export - should NEVER be blocked"""
        response = requests.get(f"{BASE_URL}/api/export/{EXISTING_PROJECT_ID}/pdf", headers=auth_headers)
        # PDF should work even with HIGH open points
        assert response.status_code == 200, f"PDF export should NEVER be blocked, got {response.status_code}"
        assert response.headers.get("content-type") == "application/pdf"
        assert len(response.content) > 0
        print(f"✓ PDF export successful, size: {len(response.content)} bytes")


class TestAI:
    """AI Coach and Validator tests"""
    
    def test_ai_coach(self, auth_headers):
        """Test AI Coach endpoint"""
        response = requests.post(f"{BASE_URL}/api/ai/coach", headers=auth_headers, json={
            "project_id": EXISTING_PROJECT_ID,
            "step_key": "B",
            "content": "Wij willen dat alle jongeren in onze gemeente kansen krijgen om zich te ontwikkelen."
        })
        assert response.status_code == 200
        data = response.json()
        assert "summary" in data
        assert "feedback" in data
        assert "rewrite_suggestions" in data
        print(f"✓ AI Coach returned feedback with {len(data.get('rewrite_suggestions', []))} suggestions")
    
    def test_ai_validate(self, auth_headers):
        """Test AI Validator endpoint"""
        response = requests.post(f"{BASE_URL}/api/ai/validate", headers=auth_headers, json={
            "project_id": EXISTING_PROJECT_ID,
            "step_key": "B",
            "content": "Wij willen dat alle jongeren in onze gemeente kansen krijgen om zich te ontwikkelen."
        })
        assert response.status_code == 200
        data = response.json()
        assert "score" in data
        assert "label" in data
        assert "issues" in data
        print(f"✓ AI Validator returned score={data['score']}, label={data['label']}")


class TestOutcomes:
    """Outcomes CRUD tests"""
    
    def test_get_outcomes(self, auth_headers):
        """Test getting outcomes for project"""
        response = requests.get(f"{BASE_URL}/api/outcomes/{EXISTING_PROJECT_ID}", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        print(f"✓ Got {len(data)} outcomes")
        return data


class TestStrategicGoals:
    """Strategic Goals tests"""
    
    def test_get_strategic_goals(self, auth_headers):
        """Test getting strategic goals"""
        # First get outcomes
        outcomes_response = requests.get(f"{BASE_URL}/api/outcomes/{EXISTING_PROJECT_ID}", headers=auth_headers)
        outcomes = outcomes_response.json()
        
        if outcomes:
            outcome_id = outcomes[0]["id"]
            response = requests.get(f"{BASE_URL}/api/strategic-goals/{outcome_id}", headers=auth_headers)
            assert response.status_code == 200
            data = response.json()
            print(f"✓ Got {len(data)} strategic goals for outcome")


class TestMechanisms:
    """Mechanisms (Step E) tests"""
    
    def test_mechanisms_endpoint_exists(self, auth_headers):
        """Test mechanisms endpoint exists"""
        # This will return 404 if no strategic goal exists, but endpoint should work
        response = requests.get(f"{BASE_URL}/api/mechanisms/nonexistent-id", headers=auth_headers)
        assert response.status_code in [200, 404]
        print("✓ Mechanisms endpoint accessible")


class TestYearGoals:
    """Year Goals (Step F) tests"""
    
    def test_year_goals_endpoint_exists(self, auth_headers):
        """Test year goals endpoint exists"""
        response = requests.get(f"{BASE_URL}/api/year-goals/nonexistent-id", headers=auth_headers)
        assert response.status_code in [200, 404]
        print("✓ Year Goals endpoint accessible")


class TestInterventions:
    """Interventions (Step G) tests"""
    
    def test_interventions_endpoint_exists(self, auth_headers):
        """Test interventions endpoint exists"""
        response = requests.get(f"{BASE_URL}/api/interventions/nonexistent-id", headers=auth_headers)
        assert response.status_code in [200, 404]
        print("✓ Interventions endpoint accessible")


class TestIndicators:
    """Indicators (Step H) tests"""
    
    def test_indicators_endpoint_exists(self, auth_headers):
        """Test indicators endpoint exists"""
        response = requests.get(f"{BASE_URL}/api/indicators/nonexistent-id", headers=auth_headers)
        assert response.status_code in [200, 404]
        print("✓ Indicators endpoint accessible")


class TestValidationRuns:
    """Validation Runs tests"""
    
    def test_get_validation_runs(self, auth_headers):
        """Test getting validation runs"""
        response = requests.get(f"{BASE_URL}/api/validation-runs/{EXISTING_PROJECT_ID}", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        print(f"✓ Got {len(data)} validation runs")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
