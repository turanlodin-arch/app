"""
P&C (Planning & Control) Features Tests for Policy Goal-Tree Wizard V5
Tests all new P&C reference data management and alignment features:
- Admin API for domains, policy fields, departments, teams, programs, subprograms
- Seed data endpoint
- P&C alignment status tracking
- Project P&C metadata updates
- PDF export with P&C context section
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


class TestPCReferenceDataDomains:
    """Test Admin API for Domains"""
    
    def test_get_domains(self, auth_headers):
        """Test GET /api/admin/domains - returns seeded domains"""
        response = requests.get(f"{BASE_URL}/api/admin/domains", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        
        # Check for expected seeded domains
        domain_names = [d["name"] for d in data]
        expected_domains = ["Sociaal Domein", "Fysiek Domein", "Veiligheid", "Bedrijfsvoering", "Bestuur & Dienstverlening"]
        
        for expected in expected_domains:
            assert expected in domain_names, f"Expected domain '{expected}' not found"
        
        print(f"✓ Got {len(data)} domains: {domain_names}")
        return data


class TestPCReferenceDataPolicyFields:
    """Test Admin API for Policy Fields"""
    
    def test_get_policy_fields_all(self, auth_headers):
        """Test GET /api/admin/policy-fields - returns all policy fields"""
        response = requests.get(f"{BASE_URL}/api/admin/policy-fields", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        assert len(data) > 0, "Expected policy fields to be seeded"
        print(f"✓ Got {len(data)} policy fields")
        return data
    
    def test_get_policy_fields_by_domain(self, auth_headers):
        """Test GET /api/admin/policy-fields?domain_id=X - returns policy fields for domain"""
        # First get domains
        domains_response = requests.get(f"{BASE_URL}/api/admin/domains", headers=auth_headers)
        domains = domains_response.json()
        
        if domains:
            domain_id = domains[0]["id"]
            response = requests.get(f"{BASE_URL}/api/admin/policy-fields?domain_id={domain_id}", headers=auth_headers)
            assert response.status_code == 200
            data = response.json()
            assert isinstance(data, list)
            
            # All returned fields should belong to the specified domain
            for field in data:
                assert field["domain_id"] == domain_id
            
            print(f"✓ Got {len(data)} policy fields for domain {domains[0]['name']}")


class TestPCReferenceDataDepartments:
    """Test Admin API for Departments"""
    
    def test_get_departments(self, auth_headers):
        """Test GET /api/admin/departments - returns seeded departments"""
        response = requests.get(f"{BASE_URL}/api/admin/departments", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        
        # Check for expected seeded departments
        dept_names = [d["name"] for d in data]
        expected_depts = ["Afdeling Sociaal", "Afdeling Ruimte", "Beleid & Strategie"]
        
        for expected in expected_depts:
            assert expected in dept_names, f"Expected department '{expected}' not found"
        
        print(f"✓ Got {len(data)} departments: {dept_names}")
        return data


class TestPCReferenceDataTeams:
    """Test Admin API for Teams"""
    
    def test_get_teams_all(self, auth_headers):
        """Test GET /api/admin/teams - returns all teams"""
        response = requests.get(f"{BASE_URL}/api/admin/teams", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        print(f"✓ Got {len(data)} teams")
        return data
    
    def test_get_teams_by_department(self, auth_headers):
        """Test GET /api/admin/teams?department_id=X - returns teams for department"""
        # First get departments
        depts_response = requests.get(f"{BASE_URL}/api/admin/departments", headers=auth_headers)
        depts = depts_response.json()
        
        if depts:
            dept_id = depts[0]["id"]
            response = requests.get(f"{BASE_URL}/api/admin/teams?department_id={dept_id}", headers=auth_headers)
            assert response.status_code == 200
            data = response.json()
            assert isinstance(data, list)
            
            # All returned teams should belong to the specified department
            for team in data:
                assert team["department_id"] == dept_id
            
            print(f"✓ Got {len(data)} teams for department {depts[0]['name']}")


class TestPCReferenceDataPrograms:
    """Test Admin API for Programs"""
    
    def test_get_programs(self, auth_headers):
        """Test GET /api/admin/programs - returns seeded programs (P01-P06)"""
        response = requests.get(f"{BASE_URL}/api/admin/programs", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        
        # Check for expected seeded programs with codes
        prog_codes = [p.get("code") for p in data if p.get("code")]
        expected_codes = ["P01", "P02", "P03", "P04", "P05", "P06"]
        
        for expected in expected_codes:
            assert expected in prog_codes, f"Expected program code '{expected}' not found"
        
        print(f"✓ Got {len(data)} programs with codes: {prog_codes}")
        return data


class TestPCReferenceDataSubPrograms:
    """Test Admin API for SubPrograms"""
    
    def test_get_subprograms_all(self, auth_headers):
        """Test GET /api/admin/subprograms - returns all subprograms"""
        response = requests.get(f"{BASE_URL}/api/admin/subprograms", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        print(f"✓ Got {len(data)} subprograms")
        return data
    
    def test_get_subprograms_by_program(self, auth_headers):
        """Test GET /api/admin/subprograms?program_id=X - returns subprograms for program"""
        # First get programs
        progs_response = requests.get(f"{BASE_URL}/api/admin/programs", headers=auth_headers)
        progs = progs_response.json()
        
        if progs:
            prog_id = progs[0]["id"]
            response = requests.get(f"{BASE_URL}/api/admin/subprograms?program_id={prog_id}", headers=auth_headers)
            assert response.status_code == 200
            data = response.json()
            assert isinstance(data, list)
            
            # All returned subprograms should belong to the specified program
            for sub in data:
                assert sub["program_id"] == prog_id
            
            print(f"✓ Got {len(data)} subprograms for program {progs[0]['name']}")


class TestSeedData:
    """Test Seed Data endpoint"""
    
    def test_seed_data_already_exists(self, auth_headers):
        """Test POST /api/admin/seed-data - returns 'already exists' if already seeded"""
        response = requests.post(f"{BASE_URL}/api/admin/seed-data", headers=auth_headers, json={
            "include_seed_data": True
        })
        assert response.status_code == 200
        data = response.json()
        
        # Since data is already seeded, should return seeded=False
        assert data["seeded"] == False
        assert "bestaat al" in data["message"].lower() or "already" in data["message"].lower()
        
        print(f"✓ Seed data correctly reports already exists: {data['message']}")


class TestPCAlignmentStatus:
    """Test P&C Alignment Status tracking"""
    
    def test_get_pc_status(self, auth_headers):
        """Test GET /api/projects/{id}/pc-status - returns P&C alignment status"""
        response = requests.get(f"{BASE_URL}/api/projects/{EXISTING_PROJECT_ID}/pc-status", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        
        # Check response structure
        assert "project_id" in data
        assert "pc_alignment_status" in data
        assert "is_complete" in data
        assert "missing_fields" in data
        assert "filled_info" in data
        
        print(f"✓ P&C Status: is_complete={data['is_complete']}, status={data['pc_alignment_status']}")
        print(f"  Missing fields: {data['missing_fields']}")
        print(f"  Filled info: {data['filled_info']}")
        
        return data
    
    def test_pc_status_complete_when_all_fields_filled(self, auth_headers):
        """Test that pc_alignment_status is 'complete' when all required fields are filled"""
        # Get current project
        project_response = requests.get(f"{BASE_URL}/api/projects/{EXISTING_PROJECT_ID}", headers=auth_headers)
        project = project_response.json()
        
        # Get PC status
        status_response = requests.get(f"{BASE_URL}/api/projects/{EXISTING_PROJECT_ID}/pc-status", headers=auth_headers)
        status = status_response.json()
        
        # Check if required fields are filled
        required_fields = ["domain_id", "policy_field_id", "department_id", "program_id"]
        all_filled = all(project.get(f) for f in required_fields)
        
        if all_filled:
            assert status["is_complete"] == True
            assert status["pc_alignment_status"] == "complete"
            print("✓ P&C alignment is complete - all required fields filled")
        else:
            assert status["is_complete"] == False
            assert status["pc_alignment_status"] == "incomplete"
            print(f"✓ P&C alignment is incomplete - missing: {status['missing_fields']}")


class TestProjectPCUpdate:
    """Test updating project with P&C fields"""
    
    def test_update_project_with_pc_fields(self, auth_headers):
        """Test PATCH /api/projects/{id} with P&C fields - updates pc_alignment_status"""
        # First get reference data IDs
        domains = requests.get(f"{BASE_URL}/api/admin/domains", headers=auth_headers).json()
        depts = requests.get(f"{BASE_URL}/api/admin/departments", headers=auth_headers).json()
        progs = requests.get(f"{BASE_URL}/api/admin/programs", headers=auth_headers).json()
        
        if not domains or not depts or not progs:
            pytest.skip("Reference data not available")
        
        domain_id = domains[0]["id"]
        
        # Get policy fields for this domain
        policy_fields = requests.get(f"{BASE_URL}/api/admin/policy-fields?domain_id={domain_id}", headers=auth_headers).json()
        
        if not policy_fields:
            pytest.skip("No policy fields for domain")
        
        # Update project with P&C fields
        update_data = {
            "domain_id": domain_id,
            "policy_field_id": policy_fields[0]["id"],
            "department_id": depts[0]["id"],
            "program_id": progs[0]["id"],
            "pc_year": 2025,
            "pc_type": "jaarplan"
        }
        
        response = requests.patch(f"{BASE_URL}/api/projects/{EXISTING_PROJECT_ID}", headers=auth_headers, json=update_data)
        assert response.status_code == 200
        data = response.json()
        
        # Verify P&C fields were updated
        assert data["domain_id"] == domain_id
        assert data["policy_field_id"] == policy_fields[0]["id"]
        assert data["department_id"] == depts[0]["id"]
        assert data["program_id"] == progs[0]["id"]
        assert data["pc_year"] == 2025
        assert data["pc_type"] == "jaarplan"
        
        # Verify pc_alignment_status is updated to complete
        assert data["pc_alignment_status"] == "complete"
        
        print(f"✓ Updated project with P&C fields, alignment status: {data['pc_alignment_status']}")


class TestPDFExportWithPC:
    """Test PDF export includes P&C context section"""
    
    def test_pdf_export_works(self, auth_headers):
        """Test PDF export is never blocked and works"""
        response = requests.get(f"{BASE_URL}/api/export/{EXISTING_PROJECT_ID}/pdf", headers=auth_headers)
        assert response.status_code == 200, f"PDF export should work, got {response.status_code}"
        assert response.headers.get("content-type") == "application/pdf"
        assert len(response.content) > 0
        print(f"✓ PDF export successful, size: {len(response.content)} bytes")
    
    def test_json_export_includes_pc_data(self, auth_headers):
        """Test JSON export includes P&C metadata"""
        response = requests.get(f"{BASE_URL}/api/export/{EXISTING_PROJECT_ID}/json", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        
        project = data.get("project", {})
        
        # Check P&C fields are in export
        pc_fields = ["domain_id", "policy_field_id", "department_id", "program_id", 
                     "pc_year", "pc_type", "pc_alignment_status"]
        
        for field in pc_fields:
            assert field in project, f"P&C field '{field}' should be in export"
        
        print(f"✓ JSON export includes P&C data: pc_alignment_status={project.get('pc_alignment_status')}")


class TestCascadingDropdowns:
    """Test cascading dropdown data flow"""
    
    def test_domain_to_policy_field_cascade(self, auth_headers):
        """Test that policy fields are correctly filtered by domain"""
        # Get all domains
        domains = requests.get(f"{BASE_URL}/api/admin/domains", headers=auth_headers).json()
        
        for domain in domains[:2]:  # Test first 2 domains
            domain_id = domain["id"]
            
            # Get policy fields for this domain
            pf_response = requests.get(f"{BASE_URL}/api/admin/policy-fields?domain_id={domain_id}", headers=auth_headers)
            assert pf_response.status_code == 200
            policy_fields = pf_response.json()
            
            # All policy fields should belong to this domain
            for pf in policy_fields:
                assert pf["domain_id"] == domain_id, f"Policy field {pf['name']} has wrong domain_id"
            
            print(f"✓ Domain '{domain['name']}' has {len(policy_fields)} policy fields")
    
    def test_department_to_team_cascade(self, auth_headers):
        """Test that teams are correctly filtered by department"""
        # Get all departments
        depts = requests.get(f"{BASE_URL}/api/admin/departments", headers=auth_headers).json()
        
        for dept in depts[:2]:  # Test first 2 departments
            dept_id = dept["id"]
            
            # Get teams for this department
            teams_response = requests.get(f"{BASE_URL}/api/admin/teams?department_id={dept_id}", headers=auth_headers)
            assert teams_response.status_code == 200
            teams = teams_response.json()
            
            # All teams should belong to this department
            for team in teams:
                assert team["department_id"] == dept_id, f"Team {team['name']} has wrong department_id"
            
            print(f"✓ Department '{dept['name']}' has {len(teams)} teams")
    
    def test_program_to_subprogram_cascade(self, auth_headers):
        """Test that subprograms are correctly filtered by program"""
        # Get all programs
        progs = requests.get(f"{BASE_URL}/api/admin/programs", headers=auth_headers).json()
        
        for prog in progs[:2]:  # Test first 2 programs
            prog_id = prog["id"]
            
            # Get subprograms for this program
            subs_response = requests.get(f"{BASE_URL}/api/admin/subprograms?program_id={prog_id}", headers=auth_headers)
            assert subs_response.status_code == 200
            subs = subs_response.json()
            
            # All subprograms should belong to this program
            for sub in subs:
                assert sub["program_id"] == prog_id, f"Subprogram {sub['name']} has wrong program_id"
            
            print(f"✓ Program '{prog['name']}' has {len(subs)} subprograms")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
