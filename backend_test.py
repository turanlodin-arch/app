#!/usr/bin/env python3
"""
Policy Goal-Tree Wizard V2 - Backend API Testing
Tests all endpoints with Dutch language interface and AI functionality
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
        self.open_point_id = None
        self.tests_run = 0
        self.tests_passed = 0
        self.test_results = []

    def log_test(self, name, success, details=""):
        """Log test results"""
        self.tests_run += 1
        if success:
            self.tests_passed += 1
            print(f"✅ {name}")
        else:
            print(f"❌ {name} - {details}")
            self.failed_tests.append({"test": name, "details": details})

    def run_test(self, name, method, endpoint, expected_status, data=None, headers=None):
        """Run a single API test"""
        url = f"{self.base_url}/api/{endpoint}"
        test_headers = {'Content-Type': 'application/json'}
        
        if self.token:
            test_headers['Authorization'] = f'Bearer {self.token}'
        
        if headers:
            test_headers.update(headers)

        try:
            if method == 'GET':
                response = requests.get(url, headers=test_headers, timeout=30)
            elif method == 'POST':
                response = requests.post(url, json=data, headers=test_headers, timeout=30)
            elif method == 'PATCH':
                response = requests.patch(url, json=data, headers=test_headers, timeout=30)
            elif method == 'DELETE':
                response = requests.delete(url, headers=test_headers, timeout=30)

            success = response.status_code == expected_status
            details = f"Expected {expected_status}, got {response.status_code}"
            
            if not success and response.text:
                try:
                    error_data = response.json()
                    details += f" - {error_data.get('detail', response.text[:100])}"
                except:
                    details += f" - {response.text[:100]}"

            self.log_test(name, success, details if not success else "")
            
            return success, response.json() if success and response.text else {}

        except Exception as e:
            self.log_test(name, False, f"Exception: {str(e)}")
            return False, {}

    def test_health_check(self):
        """Test basic health endpoints"""
        print("\n🔍 Testing Health Endpoints...")
        
        # Root endpoint
        success, _ = self.run_test(
            "Root endpoint",
            "GET", "", 200
        )
        
        # Health check
        success, _ = self.run_test(
            "Health check",
            "GET", "health", 200
        )

    def test_user_registration(self):
        """Test user registration with Dutch municipality email"""
        print("\n🔍 Testing User Registration...")
        
        # Generate unique test user
        timestamp = datetime.now().strftime('%H%M%S')
        test_email = f"test.beleidsmedewerker.{timestamp}@gemeente.amsterdam.nl"
        
        user_data = {
            "name": "Jan de Beleidsmedewerker",
            "email": test_email,
            "organization": "Gemeente Amsterdam",
            "password": "TestWachtwoord123!"
        }
        
        success, response = self.run_test(
            "User registration",
            "POST", "auth/register", 200, user_data
        )
        
        if success and 'token' in response:
            self.token = response['token']
            self.user_data = response['user']
            print(f"   📧 Registered: {test_email}")
            print(f"   🏢 Organization: {self.user_data['organization']}")
            print(f"   🆔 Tenant ID: {self.user_data['tenant_id']}")
            return True
        return False

    def test_user_login(self):
        """Test user login"""
        print("\n🔍 Testing User Login...")
        
        if not self.user_data:
            print("❌ No user data available for login test")
            return False
            
        login_data = {
            "email": self.user_data['email'],
            "password": "TestWachtwoord123!"
        }
        
        success, response = self.run_test(
            "User login",
            "POST", "auth/login", 200, login_data
        )
        
        if success and 'token' in response:
            # Update token with fresh login token
            self.token = response['token']
            return True
        return False

    def test_auth_me(self):
        """Test getting current user info"""
        print("\n🔍 Testing Auth Me Endpoint...")
        
        success, response = self.run_test(
            "Get current user",
            "GET", "auth/me", 200
        )
        
        if success:
            print(f"   👤 User: {response.get('name')}")
            print(f"   📧 Email: {response.get('email')}")
            print(f"   🏢 Org: {response.get('organization')}")
        
        return success

    def test_project_creation(self):
        """Test creating a new project"""
        print("\n🔍 Testing Project Creation...")
        
        project_data = {
            "titel": "Schuldhulpverlening Amsterdam 2024-2028",
            "domein": "Schulden",
            "periode": "2024-2028",
            "doelgroepen": "Jongeren 18-27 jaar met schulden",
            "probleemschets": "Veel jongeren in Amsterdam hebben schulden en vinden moeilijk de weg naar hulp. We willen de toegankelijkheid van schuldhulpverlening verbeteren."
        }
        
        success, response = self.run_test(
            "Create project",
            "POST", "projects", 200, project_data
        )
        
        if success and 'id' in response:
            self.project_id = response['id']
            print(f"   📋 Project ID: {self.project_id}")
            print(f"   📝 Title: {response['titel']}")
            print(f"   🏷️ Domain: {response['domein']}")
            return True
        return False

    def test_project_management(self):
        """Test project CRUD operations"""
        print("\n🔍 Testing Project Management...")
        
        if not self.project_id:
            print("❌ No project ID available")
            return False
        
        # Get all projects
        success, response = self.run_test(
            "Get all projects",
            "GET", "projects", 200
        )
        
        if success:
            print(f"   📊 Total projects: {len(response)}")
        
        # Get specific project
        success, response = self.run_test(
            "Get specific project",
            "GET", f"projects/{self.project_id}", 200
        )
        
        # Update project
        update_data = {
            "status": "in_progress"
        }
        
        success, response = self.run_test(
            "Update project status",
            "PATCH", f"projects/{self.project_id}", 200, update_data
        )
        
        return success

    def test_wizard_functionality(self):
        """Test wizard step saving and retrieval"""
        print("\n🔍 Testing Wizard Functionality...")
        
        if not self.project_id:
            print("❌ No project ID available")
            return False
        
        # Save ambitie step
        ambitie_data = {
            "project_id": self.project_id,
            "step_key": "ambitie",
            "data": {
                "tekst": "Wij willen dat alle jongeren in Amsterdam toegang hebben tot tijdige en effectieve schuldhulpverlening, zodat zij hun financiële problemen kunnen oplossen en een stabiele toekomst kunnen opbouwen."
            }
        }
        
        success, response = self.run_test(
            "Save wizard step (ambitie)",
            "POST", "wizard/save", 200, ambitie_data
        )
        
        # Get wizard data
        success, response = self.run_test(
            "Get wizard data",
            "GET", f"wizard/{self.project_id}", 200
        )
        
        if success:
            steps = response.get('steps', {})
            print(f"   📝 Saved steps: {list(steps.keys())}")
        
        # Update current step
        success, response = self.run_test(
            "Update current step",
            "PATCH", f"wizard/{self.project_id}/step/2", 200
        )
        
        return success

    def test_outcomes_management(self):
        """Test outcomes CRUD operations"""
        print("\n🔍 Testing Outcomes Management...")
        
        if not self.project_id:
            print("❌ No project ID available")
            return False
        
        # Create outcome
        outcome_data = {
            "project_id": self.project_id,
            "statement": "Voor jongeren 18-27 jaar is de gemiddelde schuld binnen 2 jaar gehalveerd",
            "doelgroep": "Jongeren 18-27 jaar",
            "termijn": "2 jaar"
        }
        
        success, response = self.run_test(
            "Create outcome",
            "POST", "outcomes", 200, outcome_data
        )
        
        if success and 'id' in response:
            self.outcome_id = response['id']
            print(f"   🎯 Outcome ID: {self.outcome_id}")
            print(f"   📋 Statement: {response['statement']}")
        
        # Get outcomes for project
        success, response = self.run_test(
            "Get project outcomes",
            "GET", f"outcomes/{self.project_id}", 200
        )
        
        if success:
            print(f"   📊 Total outcomes: {len(response)}")
        
        return success

    def test_strategic_goals(self):
        """Test strategic goals management"""
        print("\n🔍 Testing Strategic Goals...")
        
        if not self.outcome_id:
            print("❌ No outcome ID available")
            return False
        
        # Create strategic goal
        goal_data = {
            "outcome_id": self.outcome_id,
            "statement": "Verbeteren van de vindbaarheid van schuldhulpverlening via digitale kanalen"
        }
        
        success, response = self.run_test(
            "Create strategic goal",
            "POST", "strategic-goals", 200, goal_data
        )
        
        if success:
            goal_id = response['id']
            print(f"   🎯 Goal ID: {goal_id}")
            print(f"   📋 Statement: {response['statement']}")
        
        # Get strategic goals for outcome
        success, response = self.run_test(
            "Get outcome strategic goals",
            "GET", f"strategic-goals/{self.outcome_id}", 200
        )
        
        if success:
            print(f"   📊 Total goals: {len(response)}")
        
        return success

    def test_ai_features(self):
        """Test AI Coach and Validation (may fail if LLM unavailable)"""
        print("\n🔍 Testing AI Features...")
        
        if not self.project_id:
            print("❌ No project ID available")
            return False
        
        # Test AI Coach
        coach_data = {
            "project_id": self.project_id,
            "step_key": "ambitie",
            "content": "Wij willen schuldhulpverlening verbeteren voor jongeren",
            "context": {
                "project_titel": "Schuldhulpverlening Amsterdam 2024-2028",
                "doelgroepen": "Jongeren 18-27 jaar"
            }
        }
        
        success, response = self.run_test(
            "AI Coach feedback",
            "POST", "ai/coach", 200, coach_data
        )
        
        if success:
            feedback = response.get('feedback', '')
            print(f"   🤖 AI Feedback length: {len(feedback)} chars")
        
        # Test AI Validation
        validation_data = {
            "project_id": self.project_id,
            "step_key": "ambitie",
            "content": "Wij willen schuldhulpverlening verbeteren voor jongeren",
            "context": {
                "project_titel": "Schuldhulpverlening Amsterdam 2024-2028"
            }
        }
        
        success, response = self.run_test(
            "AI Validation",
            "POST", "ai/validate", 200, validation_data
        )
        
        if success:
            score = response.get('score', 0)
            label = response.get('label', 'UNKNOWN')
            print(f"   📊 Validation Score: {score}")
            print(f"   🏷️ Label: {label}")
        
        return success

    def test_document_generation(self):
        """Test AI document generation"""
        print("\n🔍 Testing Document Generation...")
        
        if not self.project_id:
            print("❌ No project ID available")
            return False
        
        generate_data = {
            "project_id": self.project_id
        }
        
        success, response = self.run_test(
            "Generate document",
            "POST", "ai/generate", 200, generate_data
        )
        
        if success:
            print(f"   📄 Generated at: {response.get('generated_at')}")
            print(f"   📝 Has goal tree: {'goal_tree' in response}")
            print(f"   📋 Has summary: {'executive_summary' in response}")
            print(f"   ⚠️ Open points: {len(response.get('open_points', []))}")
        
        return success

    def test_export_functionality(self):
        """Test JSON export"""
        print("\n🔍 Testing Export Functionality...")
        
        if not self.project_id:
            print("❌ No project ID available")
            return False
        
        success, response = self.run_test(
            "Export JSON",
            "GET", f"export/{self.project_id}/json", 200
        )
        
        if success:
            print(f"   📦 Export version: {response.get('export_version')}")
            print(f"   📅 Exported at: {response.get('exported_at')}")
            print(f"   📋 Has project data: {'project' in response}")
            print(f"   🎯 Outcomes count: {len(response.get('outcomes', []))}")
            print(f"   📊 Strategic goals count: {len(response.get('strategic_goals', []))}")
        
        return success

    def test_cleanup(self):
        """Clean up test data"""
        print("\n🧹 Cleaning up test data...")
        
        if self.project_id:
            success, _ = self.run_test(
                "Delete test project",
                "DELETE", f"projects/{self.project_id}", 200
            )
            if success:
                print(f"   🗑️ Deleted project: {self.project_id}")

    def run_all_tests(self):
        """Run complete test suite"""
        print("🚀 Starting Policy Goal-Tree Wizard API Tests")
        print(f"🌐 Base URL: {self.base_url}")
        print("=" * 60)
        
        # Core functionality tests
        self.test_health_check()
        
        if not self.test_user_registration():
            print("❌ Registration failed - stopping tests")
            return self.get_results()
        
        if not self.test_user_login():
            print("❌ Login failed - stopping tests")
            return self.get_results()
        
        self.test_auth_me()
        
        if not self.test_project_creation():
            print("❌ Project creation failed - stopping tests")
            return self.get_results()
        
        self.test_project_management()
        self.test_wizard_functionality()
        
        if not self.test_outcomes_management():
            print("❌ Outcomes management failed")
        
        self.test_strategic_goals()
        
        # AI features (may fail if LLM unavailable)
        print("\n⚠️ AI features may fail if LLM service is unavailable")
        self.test_ai_features()
        self.test_document_generation()
        
        # Export functionality
        self.test_export_functionality()
        
        # Cleanup
        self.test_cleanup()
        
        return self.get_results()

    def get_results(self):
        """Get test results summary"""
        print("\n" + "=" * 60)
        print("📊 TEST RESULTS SUMMARY")
        print("=" * 60)
        print(f"✅ Tests passed: {self.tests_passed}/{self.tests_run}")
        print(f"❌ Tests failed: {len(self.failed_tests)}")
        
        if self.failed_tests:
            print("\n🔍 Failed Tests:")
            for failure in self.failed_tests:
                print(f"   • {failure['test']}: {failure['details']}")
        
        success_rate = (self.tests_passed / self.tests_run * 100) if self.tests_run > 0 else 0
        print(f"\n📈 Success Rate: {success_rate:.1f}%")
        
        return {
            "total_tests": self.tests_run,
            "passed_tests": self.tests_passed,
            "failed_tests": self.failed_tests,
            "success_rate": success_rate
        }

def main():
    """Main test execution"""
    tester = PolicyWizardAPITester()
    results = tester.run_all_tests()
    
    # Return appropriate exit code
    return 0 if results["success_rate"] >= 80 else 1

if __name__ == "__main__":
    sys.exit(main())