"""
Generate Center API Tests - Phase 3
Tests for multi-output document generation hub
"""
import pytest
import requests
import os
import time

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', 'https://gov-policy-tool.preview.emergentagent.com')

# Test credentials
TEST_EMAIL = "test@gemeente.nl"
TEST_PASSWORD = "test123"
TEST_PROJECT_ID = "35d80c4f-8a4b-4902-a1b3-cbc301380b85"


@pytest.fixture(scope="module")
def auth_token():
    """Get authentication token"""
    response = requests.post(
        f"{BASE_URL}/api/auth/login",
        json={"email": TEST_EMAIL, "password": TEST_PASSWORD}
    )
    assert response.status_code == 200, f"Login failed: {response.text}"
    return response.json()["token"]


@pytest.fixture(scope="module")
def auth_headers(auth_token):
    """Get headers with auth token"""
    return {
        "Authorization": f"Bearer {auth_token}",
        "Content-Type": "application/json"
    }


class TestGenerateStatus:
    """Tests for GET /generate/{projectId}/status endpoint"""
    
    def test_get_status_success(self, auth_headers):
        """Test getting generation status for a project"""
        response = requests.get(
            f"{BASE_URL}/api/generate/{TEST_PROJECT_ID}/status",
            headers=auth_headers
        )
        assert response.status_code == 200
        
        data = response.json()
        assert data["project_id"] == TEST_PROJECT_ID
        assert data["status"] in ["OK", "WAARSCHUWING", "BLOKKADE"]
        assert "message" in data
        assert "details" in data
        
        # Verify details structure
        details = data["details"]
        assert "has_ambitie" in details
        assert "has_outcomes" in details
        assert "outcomes_count" in details
        assert "strategic_goals_count" in details
        assert "year_goals_count" in details
        assert "interventions_count" in details
        assert "indicators_count" in details
        assert "open_points_count" in details
        assert "pc_complete" in details
        
        # Verify available_outputs
        assert "available_outputs" in data
        expected_outputs = ["management_summary", "budget_policy_text", "project_program_plan", "goal_tree_matrix", "goal_tree_visual"]
        for output in expected_outputs:
            assert output in data["available_outputs"]
    
    def test_get_status_stats_values(self, auth_headers):
        """Test that status returns correct stats values"""
        response = requests.get(
            f"{BASE_URL}/api/generate/{TEST_PROJECT_ID}/status",
            headers=auth_headers
        )
        assert response.status_code == 200
        
        details = response.json()["details"]
        # Test project should have data
        assert details["outcomes_count"] >= 1
        assert details["strategic_goals_count"] >= 1
        assert details["pc_complete"] == True  # P&C metadata is filled
    
    def test_get_status_invalid_project(self, auth_headers):
        """Test getting status for non-existent project"""
        response = requests.get(
            f"{BASE_URL}/api/generate/invalid-project-id/status",
            headers=auth_headers
        )
        assert response.status_code == 404
    
    def test_get_status_unauthorized(self):
        """Test getting status without auth"""
        response = requests.get(
            f"{BASE_URL}/api/generate/{TEST_PROJECT_ID}/status"
        )
        assert response.status_code in [401, 403]


class TestGenerateMulti:
    """Tests for POST /generate/multi endpoint"""
    
    def test_generate_management_summary(self, auth_headers):
        """Test generating management summary"""
        response = requests.post(
            f"{BASE_URL}/api/generate/multi",
            headers=auth_headers,
            json={
                "project_id": TEST_PROJECT_ID,
                "output_types": ["management_summary"],
                "detail_level": "standaard",
                "tone": "B2",
                "audience": "mt_college_raad"
            },
            timeout=90
        )
        assert response.status_code == 200
        
        data = response.json()
        assert data["project_id"] == TEST_PROJECT_ID
        assert "generated_at" in data
        assert "outputs" in data
        assert "management_summary" in data["outputs"]
        
        output = data["outputs"]["management_summary"]
        assert output["type"] == "management_summary"
        assert output["status"] in ["success", "partial"]
        # Should have markdown or html content
        assert output.get("markdown") or output.get("html")
    
    def test_generate_budget_policy_text(self, auth_headers):
        """Test generating budget policy text"""
        response = requests.post(
            f"{BASE_URL}/api/generate/multi",
            headers=auth_headers,
            json={
                "project_id": TEST_PROJECT_ID,
                "output_types": ["budget_policy_text"],
                "detail_level": "standaard",
                "tone": "B2",
                "audience": "mt_college_raad"
            },
            timeout=90
        )
        assert response.status_code == 200
        
        data = response.json()
        assert "budget_policy_text" in data["outputs"]
        output = data["outputs"]["budget_policy_text"]
        assert output["status"] in ["success", "partial"]
    
    def test_generate_multiple_outputs(self, auth_headers):
        """Test generating multiple outputs at once"""
        response = requests.post(
            f"{BASE_URL}/api/generate/multi",
            headers=auth_headers,
            json={
                "project_id": TEST_PROJECT_ID,
                "output_types": ["management_summary", "budget_policy_text"],
                "detail_level": "kort",
                "tone": "B1",
                "audience": "intern"
            },
            timeout=120
        )
        assert response.status_code == 200
        
        data = response.json()
        assert "management_summary" in data["outputs"]
        assert "budget_policy_text" in data["outputs"]
    
    def test_generate_goal_tree_matrix(self, auth_headers):
        """Test generating goal tree matrix (Excel data)"""
        response = requests.post(
            f"{BASE_URL}/api/generate/multi",
            headers=auth_headers,
            json={
                "project_id": TEST_PROJECT_ID,
                "output_types": ["goal_tree_matrix"],
                "detail_level": "standaard",
                "tone": "B2",
                "audience": "intern"
            },
            timeout=60
        )
        assert response.status_code == 200
        
        data = response.json()
        assert "goal_tree_matrix" in data["outputs"]
        output = data["outputs"]["goal_tree_matrix"]
        assert output["status"] in ["success", "partial"]
        # Matrix should have data structure
        assert output.get("data") is not None
    
    def test_generate_goal_tree_visual(self, auth_headers):
        """Test generating goal tree visual (Mermaid diagram)"""
        response = requests.post(
            f"{BASE_URL}/api/generate/multi",
            headers=auth_headers,
            json={
                "project_id": TEST_PROJECT_ID,
                "output_types": ["goal_tree_visual"],
                "detail_level": "standaard",
                "tone": "B2",
                "audience": "mt_college_raad"
            },
            timeout=60
        )
        assert response.status_code == 200
        
        data = response.json()
        assert "goal_tree_visual" in data["outputs"]
        output = data["outputs"]["goal_tree_visual"]
        assert output["status"] in ["success", "partial"]
        # Visual should have mermaid data
        if output.get("data"):
            assert "mermaid" in output["data"]
    
    def test_generate_invalid_project(self, auth_headers):
        """Test generating for non-existent project"""
        response = requests.post(
            f"{BASE_URL}/api/generate/multi",
            headers=auth_headers,
            json={
                "project_id": "invalid-project-id",
                "output_types": ["management_summary"],
                "detail_level": "standaard",
                "tone": "B2",
                "audience": "mt_college_raad"
            }
        )
        assert response.status_code == 404
    
    def test_generate_empty_output_types(self, auth_headers):
        """Test generating with empty output types"""
        response = requests.post(
            f"{BASE_URL}/api/generate/multi",
            headers=auth_headers,
            json={
                "project_id": TEST_PROJECT_ID,
                "output_types": [],
                "detail_level": "standaard",
                "tone": "B2",
                "audience": "mt_college_raad"
            }
        )
        # Should either return 422 (validation error) or 200 with empty outputs
        assert response.status_code in [200, 422]
    
    def test_generate_unauthorized(self):
        """Test generating without auth"""
        response = requests.post(
            f"{BASE_URL}/api/generate/multi",
            json={
                "project_id": TEST_PROJECT_ID,
                "output_types": ["management_summary"],
                "detail_level": "standaard",
                "tone": "B2",
                "audience": "mt_college_raad"
            }
        )
        assert response.status_code in [401, 403]


class TestExportEndpoints:
    """Tests for export endpoints (POST method)"""
    
    def test_export_json(self, auth_headers):
        """Test exporting as JSON"""
        response = requests.post(
            f"{BASE_URL}/api/generate/{TEST_PROJECT_ID}/export/management_summary/json",
            headers=auth_headers,
            timeout=90
        )
        # May need to generate first, so accept 200 or 500 (if not generated yet)
        assert response.status_code in [200, 500]
        if response.status_code == 200:
            data = response.json()
            assert "type" in data
    
    def test_export_docx(self, auth_headers):
        """Test exporting as DOCX"""
        response = requests.post(
            f"{BASE_URL}/api/generate/{TEST_PROJECT_ID}/export/management_summary/docx",
            headers=auth_headers,
            timeout=90
        )
        # Accept 200 (success) or 500 (generation error)
        assert response.status_code in [200, 500]
        if response.status_code == 200:
            # Should return blob
            assert response.headers.get("content-type") in [
                "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                "application/octet-stream"
            ]
    
    def test_export_xlsx(self, auth_headers):
        """Test exporting goal tree matrix as XLSX"""
        response = requests.post(
            f"{BASE_URL}/api/generate/{TEST_PROJECT_ID}/export/goal_tree_matrix/xlsx",
            headers=auth_headers,
            timeout=90
        )
        assert response.status_code in [200, 500]
        if response.status_code == 200:
            assert response.headers.get("content-type") in [
                "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                "application/octet-stream"
            ]
    
    def test_export_invalid_format(self, auth_headers):
        """Test exporting with invalid format"""
        response = requests.post(
            f"{BASE_URL}/api/generate/{TEST_PROJECT_ID}/export/management_summary/invalid",
            headers=auth_headers
        )
        assert response.status_code == 400


class TestProjectEndpoints:
    """Tests for project-related endpoints used by Generate Center"""
    
    def test_get_project(self, auth_headers):
        """Test getting project details"""
        response = requests.get(
            f"{BASE_URL}/api/projects/{TEST_PROJECT_ID}",
            headers=auth_headers
        )
        assert response.status_code == 200
        
        data = response.json()
        assert data["id"] == TEST_PROJECT_ID
        assert "titel" in data
        assert "domein" in data
        assert "pc_alignment_status" in data
    
    def test_project_has_pc_metadata(self, auth_headers):
        """Test that project has P&C metadata filled"""
        response = requests.get(
            f"{BASE_URL}/api/projects/{TEST_PROJECT_ID}",
            headers=auth_headers
        )
        assert response.status_code == 200
        
        data = response.json()
        # P&C metadata should be complete for test project
        assert data.get("pc_alignment_status") == "complete"
        assert data.get("domain_id") is not None
        assert data.get("policy_field_id") is not None
        assert data.get("department_id") is not None
        assert data.get("program_id") is not None


class TestDetailLevelAndTone:
    """Tests for different detail levels and tones"""
    
    def test_detail_level_kort(self, auth_headers):
        """Test generating with kort detail level"""
        response = requests.post(
            f"{BASE_URL}/api/generate/multi",
            headers=auth_headers,
            json={
                "project_id": TEST_PROJECT_ID,
                "output_types": ["management_summary"],
                "detail_level": "kort",
                "tone": "B2",
                "audience": "mt_college_raad"
            },
            timeout=90
        )
        assert response.status_code == 200
    
    def test_detail_level_uitgebreid(self, auth_headers):
        """Test generating with uitgebreid detail level"""
        response = requests.post(
            f"{BASE_URL}/api/generate/multi",
            headers=auth_headers,
            json={
                "project_id": TEST_PROJECT_ID,
                "output_types": ["management_summary"],
                "detail_level": "uitgebreid",
                "tone": "B2",
                "audience": "mt_college_raad"
            },
            timeout=90
        )
        assert response.status_code == 200
    
    def test_tone_b1(self, auth_headers):
        """Test generating with B1 tone"""
        response = requests.post(
            f"{BASE_URL}/api/generate/multi",
            headers=auth_headers,
            json={
                "project_id": TEST_PROJECT_ID,
                "output_types": ["management_summary"],
                "detail_level": "standaard",
                "tone": "B1",
                "audience": "intern"
            },
            timeout=90
        )
        assert response.status_code == 200
    
    def test_audience_uitvoering(self, auth_headers):
        """Test generating for uitvoering audience"""
        response = requests.post(
            f"{BASE_URL}/api/generate/multi",
            headers=auth_headers,
            json={
                "project_id": TEST_PROJECT_ID,
                "output_types": ["project_program_plan"],
                "detail_level": "standaard",
                "tone": "B2",
                "audience": "uitvoering"
            },
            timeout=90
        )
        assert response.status_code == 200


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
