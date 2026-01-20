#!/usr/bin/env python3
"""
Policy Goal-Tree Wizard V3 - Backend API Testing
Tests all endpoints including new V3 features: Steps E-H (Mechanisms, Year Goals, Interventions, Indicators)
"""

import requests
import json
import sys
from datetime import datetime
import time

class PolicyWizardAPITester:
    def __init__(self, base_url="https://goal-tree-maker.preview.emergentagent.com"):
        self.base_url = base_url
        self.api_url = f"{base_url}/api"
        self.token = None
        self.user_data = None
        self.project_id = None
        self.outcome_id = None
        self.strategic_goal_id = None
        self.mechanism_id = None
        self.year_goal_id = None
        self.intervention_id = None
        self.indicator_id = None
        self.open_point_id = None
        self.tests_run = 0
        self.tests_passed = 0
        self.test_results = []

    def log_test(self, name, success, details="", expected_status=None, actual_status=None):
        """Log test result"""
        self.tests_run += 1
        if success:
            self.tests_passed += 1
            print(f"✅ {name}")
        else:
            print(f"❌ {name} - {details}")
            if expected_status and actual_status:
                print(f"   Expected: {expected_status}, Got: {actual_status}")
        
        self.test_results.append({
            "name": name,
            "success": success,
            "details": details,
            "expected_status": expected_status,
            "actual_status": actual_status
        })

    def make_request(self, method, endpoint, data=None, expected_status=200):
        """Make API request with error handling"""
        url = f"{self.api_url}/{endpoint}"
        headers = {'Content-Type': 'application/json'}
        if self.token:
            headers['Authorization'] = f'Bearer {self.token}'

        try:
            if method == 'GET':
                response = requests.get(url, headers=headers, timeout=30)
            elif method == 'POST':
                response = requests.post(url, json=data, headers=headers, timeout=30)
            elif method == 'PATCH':
                response = requests.patch(url, json=data, headers=headers, timeout=30)
            elif method == 'DELETE':
                response = requests.delete(url, headers=headers, timeout=30)
            
            success = response.status_code == expected_status
            response_data = {}
            try:
                response_data = response.json()
            except:
                response_data = {"raw_response": response.text[:200]}
            
            return success, response.status_code, response_data
        except Exception as e:
            return False, 0, {"error": str(e)}

    def test_health_check(self):
        """Test basic health endpoints"""
        print("\n🔍 Testing Health Endpoints...")
        
        # Root endpoint
        success, status, data = self.make_request('GET', '', expected_status=200)
        self.log_test("Root endpoint", success, 
                     f"Response: {data.get('message', 'No message')}", 200, status)
        
        # Health endpoint
        success, status, data = self.make_request('GET', 'health', expected_status=200)
        self.log_test("Health check", success, 
                     f"Status: {data.get('status', 'Unknown')}", 200, status)

    def test_authentication(self):
        """Test authentication with existing user"""
        print("\n🔍 Testing Authentication...")
        
        # Test login with existing credentials
        login_data = {
            "email": "test@gemeente.nl",
            "password": "test123"
        }
        
        success, status, data = self.make_request('POST', 'auth/login', login_data, expected_status=200)
        
        if success and 'token' in data:
            self.token = data['token']
            self.user_data = data['user']
            self.log_test("Login with existing user", True, 
                         f"User: {data['user']['name']}")
        else:
            self.log_test("Login with existing user", False, 
                         f"Login failed: {data.get('detail', 'Unknown error')}", 200, status)
            return False
        
        # Test get current user
        success, status, data = self.make_request('GET', 'auth/me', expected_status=200)
        self.log_test("Get current user", success, 
                     f"User ID: {data.get('id', 'Unknown')}", 200, status)
        
        return True

    def test_projects(self):
        """Test project management"""
        print("\n🔍 Testing Project Management...")
        
        # Get existing projects
        success, status, data = self.make_request('GET', 'projects', expected_status=200)
        self.log_test("Get projects list", success, 
                     f"Found {len(data) if isinstance(data, list) else 0} projects", 200, status)
        
        # Create new project
        project_data = {
            "titel": f"Test Project {datetime.now().strftime('%H%M%S')}",
            "domein": "Jeugd",
            "periode": "2024-2026",
            "doelgroepen": "Jongeren 18-27 jaar",
            "probleemschets": "Test probleemschets voor automatische testing van de Policy Goal-Tree Wizard V2."
        }
        
        success, status, data = self.make_request('POST', 'projects', project_data, expected_status=200)
        if success and 'id' in data:
            self.project_id = data['id']
            self.log_test("Create project", True, f"Project ID: {self.project_id}")
        else:
            self.log_test("Create project", False, 
                         f"Creation failed: {data.get('detail', 'Unknown error')}", 200, status)
            return False
        
        # Get specific project
        success, status, data = self.make_request('GET', f'projects/{self.project_id}', expected_status=200)
        self.log_test("Get specific project", success, 
                     f"Title: {data.get('titel', 'Unknown')}", 200, status)
        
        # Update project
        update_data = {"status": "in_progress"}
        success, status, data = self.make_request('PATCH', f'projects/{self.project_id}', update_data, expected_status=200)
        self.log_test("Update project", success, 
                     f"Status: {data.get('status', 'Unknown')}", 200, status)
        
        return True

    def test_wizard_steps(self):
        """Test wizard step management"""
        print("\n🔍 Testing Wizard Steps...")
        
        if not self.project_id:
            self.log_test("Wizard steps", False, "No project ID available")
            return False
        
        # Save wizard step data
        step_data = {
            "project_id": self.project_id,
            "step_key": "ambitie",
            "data": {
                "tekst": "Onze ambitie is dat alle jongeren financieel zelfredzaam zijn en geen problematische schulden hebben binnen 5 jaar."
            }
        }
        
        success, status, data = self.make_request('POST', 'wizard/save', step_data, expected_status=200)
        self.log_test("Save wizard step", success, 
                     f"Timestamp: {data.get('timestamp', 'Unknown')}", 200, status)
        
        # Get wizard data
        success, status, data = self.make_request('GET', f'wizard/{self.project_id}', expected_status=200)
        self.log_test("Get wizard data", success, 
                     f"Steps: {len(data.get('steps', {}))}", 200, status)
        
        # Update current step
        success, status, data = self.make_request('PATCH', f'wizard/{self.project_id}/step/2', expected_status=200)
        self.log_test("Update current step", success, 
                     f"Step: {data.get('current_step', 'Unknown')}", 200, status)
        
        return True

    def test_outcomes(self):
        """Test outcomes management"""
        print("\n🔍 Testing Outcomes...")
        
        if not self.project_id:
            self.log_test("Outcomes", False, "No project ID available")
            return False
        
        # Create outcome
        outcome_data = {
            "project_id": self.project_id,
            "statement": "Voor jongeren 18-27 jaar is de gemiddelde schuldenlast binnen 2 jaar gehalveerd",
            "doelgroep": "Jongeren 18-27 jaar",
            "termijn": "2 jaar"
        }
        
        success, status, data = self.make_request('POST', 'outcomes', outcome_data, expected_status=200)
        if success and 'id' in data:
            self.outcome_id = data['id']
            self.log_test("Create outcome", True, f"Outcome ID: {self.outcome_id}")
        else:
            self.log_test("Create outcome", False, 
                         f"Creation failed: {data.get('detail', 'Unknown error')}", 200, status)
            return False
        
        # Get outcomes by project
        success, status, data = self.make_request('GET', f'outcomes/{self.project_id}', expected_status=200)
        self.log_test("Get outcomes by project", success, 
                     f"Found {len(data) if isinstance(data, list) else 0} outcomes", 200, status)
        
        return True

    def test_strategic_goals(self):
        """Test strategic goals management"""
        print("\n🔍 Testing Strategic Goals...")
        
        if not self.outcome_id:
            self.log_test("Strategic goals", False, "No outcome ID available")
            return False
        
        # Create strategic goal
        goal_data = {
            "outcome_id": self.outcome_id,
            "statement": "Vroegsignalering van schulden verbeteren door samenwerking met ketenpartners"
        }
        
        success, status, data = self.make_request('POST', 'strategic-goals', goal_data, expected_status=200)
        if success and 'id' in data:
            self.strategic_goal_id = data['id']
            self.log_test("Create strategic goal", True, f"Goal ID: {self.strategic_goal_id}")
        else:
            self.log_test("Create strategic goal", False, 
                         f"Creation failed: {data.get('detail', 'Unknown error')}", 200, status)
            return False
        
        # Get strategic goals by outcome
        success, status, data = self.make_request('GET', f'strategic-goals/{self.outcome_id}', expected_status=200)
        self.log_test("Get strategic goals by outcome", success, 
                     f"Found {len(data) if isinstance(data, list) else 0} goals", 200, status)
        
        return True

    def test_mechanisms(self):
        """Test mechanisms management (Step E)"""
        print("\n🔍 Testing Mechanisms (Step E)...")
        
        if not self.strategic_goal_id:
            self.log_test("Mechanisms", False, "No strategic goal ID available")
            return False
        
        # Create mechanism
        mechanism_data = {
            "strategic_goal_id": self.strategic_goal_id,
            "statement": "Door vroegsignalering kunnen we schulden aanpakken voordat ze problematisch worden",
            "assumptions": "Ketenpartners zijn bereid om informatie te delen",
            "risks": "Privacy wetgeving kan samenwerking beperken"
        }
        
        success, status, data = self.make_request('POST', 'mechanisms', mechanism_data, expected_status=200)
        if success and 'id' in data:
            self.mechanism_id = data['id']
            self.log_test("Create mechanism", True, f"Mechanism ID: {self.mechanism_id}")
        else:
            self.log_test("Create mechanism", False, 
                         f"Creation failed: {data.get('detail', 'Unknown error')}", 200, status)
            return False
        
        # Get mechanisms by strategic goal
        success, status, data = self.make_request('GET', f'mechanisms/{self.strategic_goal_id}', expected_status=200)
        self.log_test("Get mechanisms by strategic goal", success, 
                     f"Found {len(data) if isinstance(data, list) else 0} mechanisms", 200, status)
        
        return True

    def test_year_goals(self):
        """Test year goals management (Step F)"""
        print("\n🔍 Testing Year Goals (Step F)...")
        
        if not self.strategic_goal_id:
            self.log_test("Year goals", False, "No strategic goal ID available")
            return False
        
        # Create year goal
        year_goal_data = {
            "strategic_goal_id": self.strategic_goal_id,
            "statement": "In 2025 zijn 500 jongeren bereikt met preventieve schuldhulp",
            "year": 2025
        }
        
        success, status, data = self.make_request('POST', 'year-goals', year_goal_data, expected_status=200)
        if success and 'id' in data:
            self.year_goal_id = data['id']
            self.log_test("Create year goal", True, f"Year Goal ID: {self.year_goal_id}")
        else:
            self.log_test("Create year goal", False, 
                         f"Creation failed: {data.get('detail', 'Unknown error')}", 200, status)
            return False
        
        # Get year goals by strategic goal
        success, status, data = self.make_request('GET', f'year-goals/{self.strategic_goal_id}', expected_status=200)
        self.log_test("Get year goals by strategic goal", success, 
                     f"Found {len(data) if isinstance(data, list) else 0} year goals", 200, status)
        
        return True

    def test_interventions(self):
        """Test interventions management (Step G)"""
        print("\n🔍 Testing Interventions (Step G)...")
        
        if not self.year_goal_id:
            self.log_test("Interventions", False, "No year goal ID available")
            return False
        
        # Create intervention
        intervention_data = {
            "year_goal_id": self.year_goal_id,
            "statement": "Training schuldenpreventie voor jongerenwerkers",
            "owner": "Afdeling Jeugd",
            "timeline": "Q1-Q2 2025",
            "budget_tag": "€50.000"
        }
        
        success, status, data = self.make_request('POST', 'interventions', intervention_data, expected_status=200)
        if success and 'id' in data:
            self.intervention_id = data['id']
            self.log_test("Create intervention", True, f"Intervention ID: {self.intervention_id}")
        else:
            self.log_test("Create intervention", False, 
                         f"Creation failed: {data.get('detail', 'Unknown error')}", 200, status)
            return False
        
        # Get interventions by year goal
        success, status, data = self.make_request('GET', f'interventions/{self.year_goal_id}', expected_status=200)
        self.log_test("Get interventions by year goal", success, 
                     f"Found {len(data) if isinstance(data, list) else 0} interventions", 200, status)
        
        return True

    def test_indicators(self):
        """Test indicators management (Step H)"""
        print("\n🔍 Testing Indicators (Step H)...")
        
        if not self.year_goal_id:
            self.log_test("Indicators", False, "No year goal ID available")
            return False
        
        # Create indicator
        indicator_data = {
            "year_goal_id": self.year_goal_id,
            "indicator_type": "outcome",
            "definition": "Aantal jongeren met problematische schulden",
            "unit": "aantal",
            "source": "CBS",
            "frequency": "jaarlijks",
            "owner": "Beleidsmedewerker Jeugd"
        }
        
        success, status, data = self.make_request('POST', 'indicators', indicator_data, expected_status=200)
        if success and 'id' in data:
            self.indicator_id = data['id']
            self.log_test("Create indicator", True, f"Indicator ID: {self.indicator_id}")
        else:
            self.log_test("Create indicator", False, 
                         f"Creation failed: {data.get('detail', 'Unknown error')}", 200, status)
            return False
        
        # Get indicators by year goal
        success, status, data = self.make_request('GET', f'indicators/{self.year_goal_id}', expected_status=200)
        self.log_test("Get indicators by year goal", success, 
                     f"Found {len(data) if isinstance(data, list) else 0} indicators", 200, status)
        
        return True

    def test_ai_functionality(self):
        """Test AI Coach and Validator endpoints"""
        print("\n🔍 Testing AI Functionality...")
        
        if not self.project_id:
            self.log_test("AI functionality", False, "No project ID available")
            return False
        
        # Test AI Coach
        coach_request = {
            "project_id": self.project_id,
            "step_key": "B",
            "content": "Onze ambitie is dat alle jongeren financieel zelfredzaam zijn.",
            "context": {
                "project_titel": "Test Project",
                "doelgroepen": "Jongeren 18-27 jaar"
            }
        }
        
        print("   Testing AI Coach (may take 10-15 seconds)...")
        success, status, data = self.make_request('POST', 'ai/coach', coach_request, expected_status=200)
        self.log_test("AI Coach", success, 
                     f"Summary length: {len(data.get('summary', '')) if success else 'Failed'}", 200, status)
        
        # Test AI Validator
        validator_request = {
            "project_id": self.project_id,
            "step_key": "B",
            "content": "Onze ambitie is dat alle jongeren financieel zelfredzaam zijn.",
            "context": {
                "project_titel": "Test Project",
                "doelgroepen": "Jongeren 18-27 jaar"
            }
        }
        
        print("   Testing AI Validator (may take 10-15 seconds)...")
        success, status, data = self.make_request('POST', 'ai/validate', validator_request, expected_status=200)
        if success:
            self.log_test("AI Validator", True, 
                         f"Score: {data.get('score', 'Unknown')}, Label: {data.get('label', 'Unknown')}")
        else:
            self.log_test("AI Validator", False, 
                         f"Validation failed: {data.get('detail', 'Unknown error')}", 200, status)
        
        return True

    def test_open_points(self):
        """Test open points management"""
        print("\n🔍 Testing Open Points...")
        
        if not self.project_id:
            self.log_test("Open points", False, "No project ID available")
            return False
        
        # Get open points (should be created by AI validation)
        success, status, data = self.make_request('GET', f'open-points/{self.project_id}', expected_status=200)
        open_points_count = len(data) if isinstance(data, list) else 0
        self.log_test("Get open points", success, 
                     f"Found {open_points_count} open points", 200, status)
        
        # If we have open points, test updating one
        if success and isinstance(data, list) and len(data) > 0:
            self.open_point_id = data[0]['id']
            update_data = {
                "status": "resolved",
                "resolution_text": "Test resolution for automated testing"
            }
            
            success, status, response = self.make_request('PATCH', f'open-points/{self.open_point_id}', update_data, expected_status=200)
            self.log_test("Update open point", success, 
                         f"Status: {response.get('status', 'Unknown')}", 200, status)
        
        return True

    def test_validation_runs(self):
        """Test validation runs history"""
        print("\n🔍 Testing Validation Runs...")
        
        if not self.project_id:
            self.log_test("Validation runs", False, "No project ID available")
            return False
        
        # Get validation runs
        success, status, data = self.make_request('GET', f'validation-runs/{self.project_id}', expected_status=200)
        runs_count = len(data) if isinstance(data, list) else 0
        self.log_test("Get validation runs", success, 
                     f"Found {runs_count} validation runs", 200, status)
        
        return True

    def test_export_functionality(self):
        """Test export readiness and functionality"""
        print("\n🔍 Testing Export Functionality...")
        
        if not self.project_id:
            self.log_test("Export functionality", False, "No project ID available")
            return False
        
        # Check export readiness
        success, status, data = self.make_request('GET', f'export/{self.project_id}/readiness', expected_status=200)
        if success:
            can_export = data.get('can_export', False)
            self.log_test("Check export readiness", True, 
                         f"Can export: {can_export}, Warnings: {len(data.get('warnings', []))}")
        else:
            self.log_test("Check export readiness", False, 
                         f"Check failed: {data.get('detail', 'Unknown error')}", 200, status)
        
        # Test JSON export
        success, status, data = self.make_request('GET', f'export/{self.project_id}/json', expected_status=200)
        if success:
            export_version = data.get('export_version', 'Unknown')
            self.log_test("JSON export", True, f"Export version: {export_version}")
        else:
            self.log_test("JSON export", False, 
                         f"Export failed: {data.get('detail', 'Unknown error')}", 200, status)
        
        return True

    def test_document_generation(self):
        """Test AI document generation"""
        print("\n🔍 Testing Document Generation...")
        
        if not self.project_id:
            self.log_test("Document generation", False, "No project ID available")
            return False
        
        # Test document generation
        generate_request = {"project_id": self.project_id}
        
        print("   Testing document generation (may take 15-20 seconds)...")
        success, status, data = self.make_request('POST', 'ai/generate', generate_request, expected_status=200)
        if success:
            has_summary = bool(data.get('executive_summary'))
            has_goal_tree = bool(data.get('goal_tree'))
            self.log_test("AI document generation", True, 
                         f"Has summary: {has_summary}, Has goal tree: {has_goal_tree}")
        else:
            self.log_test("AI document generation", False, 
                         f"Generation failed: {data.get('detail', 'Unknown error')}", 200, status)
        
        return True

    def cleanup(self):
        """Clean up test data"""
        print("\n🧹 Cleaning up test data...")
        
        # Delete indicator
        if hasattr(self, 'indicator_id') and self.indicator_id:
            success, status, data = self.make_request('DELETE', f'indicators/{self.indicator_id}', expected_status=200)
            self.log_test("Delete indicator", success, "", 200, status)
        
        # Delete intervention
        if hasattr(self, 'intervention_id') and self.intervention_id:
            success, status, data = self.make_request('DELETE', f'interventions/{self.intervention_id}', expected_status=200)
            self.log_test("Delete intervention", success, "", 200, status)
        
        # Delete year goal
        if hasattr(self, 'year_goal_id') and self.year_goal_id:
            success, status, data = self.make_request('DELETE', f'year-goals/{self.year_goal_id}', expected_status=200)
            self.log_test("Delete year goal", success, "", 200, status)
        
        # Delete mechanism
        if hasattr(self, 'mechanism_id') and self.mechanism_id:
            success, status, data = self.make_request('DELETE', f'mechanisms/{self.mechanism_id}', expected_status=200)
            self.log_test("Delete mechanism", success, "", 200, status)
        
        # Delete strategic goal
        if self.strategic_goal_id:
            success, status, data = self.make_request('DELETE', f'strategic-goals/{self.strategic_goal_id}', expected_status=200)
            self.log_test("Delete strategic goal", success, "", 200, status)
        
        # Delete outcome
        if self.outcome_id:
            success, status, data = self.make_request('DELETE', f'outcomes/{self.outcome_id}', expected_status=200)
            self.log_test("Delete outcome", success, "", 200, status)
        
        # Delete project
        if self.project_id:
            success, status, data = self.make_request('DELETE', f'projects/{self.project_id}', expected_status=200)
            self.log_test("Delete project", success, "", 200, status)

    def run_all_tests(self):
        """Run all tests in sequence"""
        print("🚀 Starting Policy Goal-Tree Wizard V3 API Tests")
        print(f"Testing against: {self.base_url}")
        print("=" * 60)
        
        # Run tests in logical order
        self.test_health_check()
        
        if not self.test_authentication():
            print("\n❌ Authentication failed - stopping tests")
            return False
        
        self.test_projects()
        self.test_wizard_steps()
        self.test_outcomes()
        self.test_strategic_goals()
        self.test_mechanisms()
        self.test_year_goals()
        self.test_interventions()
        self.test_indicators()
        self.test_ai_functionality()
        self.test_open_points()
        self.test_validation_runs()
        self.test_export_functionality()
        self.test_document_generation()
        
        # Cleanup
        self.cleanup()
        
        # Print summary
        print("\n" + "=" * 60)
        print(f"📊 Test Summary: {self.tests_passed}/{self.tests_run} tests passed")
        
        if self.tests_passed == self.tests_run:
            print("🎉 All tests passed!")
            return True
        else:
            print("⚠️  Some tests failed. Check details above.")
            failed_tests = [t for t in self.test_results if not t['success']]
            print(f"\nFailed tests ({len(failed_tests)}):")
            for test in failed_tests:
                print(f"  - {test['name']}: {test['details']}")
            return False

def main():
    """Main test execution"""
    tester = PolicyWizardAPITester()
    success = tester.run_all_tests()
    return 0 if success else 1

if __name__ == "__main__":
    sys.exit(main())