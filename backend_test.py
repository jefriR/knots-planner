#!/usr/bin/env python3
"""
Backend API Testing Suite for Knots Wedding CRM
Tests all major endpoints with proper authentication
"""

import requests
import sys
import json
from datetime import datetime, timedelta

class WeddingCRMTester:
    def __init__(self, base_url="https://wedding-finance-hub-1.preview.emergentagent.com/api"):
        self.base_url = base_url
        self.token = None
        self.leader_user = None
        self.tests_run = 0
        self.tests_passed = 0
        self.category_id = None
        self.project_id = None
        self.budget_item_id = None
        self.installment_id = None
        # New invitation/RSVP test data
        self.invitation_id = None
        self.rsvp_id = None

    def run_test(self, name, method, endpoint, expected_status, data=None, headers=None):
        """Run a single API test"""
        url = f"{self.base_url}/{endpoint}"
        if headers is None:
            headers = {'Content-Type': 'application/json'}
        
        if self.token:
            headers['Authorization'] = f'Bearer {self.token}'

        self.tests_run += 1
        print(f"\n🔍 Testing {name}...")
        
        try:
            if method == 'GET':
                response = requests.get(url, headers=headers)
            elif method == 'POST':
                response = requests.post(url, json=data, headers=headers)
            elif method == 'PUT':
                response = requests.put(url, json=data, headers=headers)
            elif method == 'DELETE':
                response = requests.delete(url, headers=headers)

            success = response.status_code == expected_status
            if success:
                self.tests_passed += 1
                print(f"✅ Passed - Status: {response.status_code}")
                try:
                    return success, response.json()
                except:
                    return success, {}
            else:
                print(f"❌ Failed - Expected {expected_status}, got {response.status_code}")
                try:
                    error_detail = response.json()
                    print(f"   Error: {error_detail}")
                except:
                    print(f"   Error: {response.text[:200]}")
                return False, {}

        except Exception as e:
            print(f"❌ Failed - Error: {str(e)}")
            return False, {}

    def test_login(self):
        """Test login with default leader credentials"""
        print(f"\n{'='*50}")
        print("🔐 TESTING AUTHENTICATION")
        print(f"{'='*50}")
        
        success, response = self.run_test(
            "Leader Login",
            "POST",
            "auth/login",
            200,
            data={"email": "admin@knots.com", "password": "admin123"}
        )
        if success and 'token' in response:
            self.token = response['token']
            self.leader_user = response['user']
            print(f"   User: {self.leader_user.get('full_name')} ({self.leader_user.get('role')})")
            return True
        return False

    def test_auth_me(self):
        """Test get current user info"""
        success, response = self.run_test(
            "Get Current User",
            "GET", 
            "auth/me",
            200
        )
        return success

    def test_categories(self):
        """Test category management"""
        print(f"\n{'='*50}")
        print("📁 TESTING CATEGORIES")
        print(f"{'='*50}")
        
        # Get categories (should have defaults)
        success, response = self.run_test(
            "Get Categories",
            "GET",
            "categories",
            200
        )
        if success and response:
            categories = response
            if len(categories) > 0:
                self.category_id = categories[0]['id']
                print(f"   Found {len(categories)} categories, using: {categories[0]['name']}")
            
        # Create new category
        success, response = self.run_test(
            "Create Category", 
            "POST",
            "categories",
            200,
            data={"name": "Test Category", "description": "Test category for API testing"}
        )
        if success and response:
            test_cat_id = response['id']
            print(f"   Created test category with ID: {test_cat_id}")
            
            # Delete test category
            self.run_test(
                "Delete Test Category",
                "DELETE", 
                f"categories/{test_cat_id}",
                200
            )
        
        return success

    def test_users_management(self):
        """Test user management (leader only)"""
        print(f"\n{'='*50}")
        print("👥 TESTING USER MANAGEMENT")
        print(f"{'='*50}")
        
        # Get users
        success, response = self.run_test(
            "Get Users",
            "GET",
            "users", 
            200
        )
        if success:
            print(f"   Found {len(response)} users")
        
        # Create test user
        test_email = f"test_{datetime.now().strftime('%H%M%S')}@test.com"
        success, response = self.run_test(
            "Create Test User",
            "POST",
            "users",
            200,
            data={
                "email": test_email,
                "full_name": "Test User",
                "password": "TestPass123",
                "role": "client"
            }
        )
        
        if success and response:
            test_user_id = response['id']
            print(f"   Created test user with ID: {test_user_id}")
            
            # Delete test user
            self.run_test(
                "Delete Test User",
                "DELETE",
                f"users/{test_user_id}",
                200
            )
        
        return success

    def test_projects(self):
        """Test project management"""
        print(f"\n{'='*50}")
        print("💒 TESTING PROJECTS")
        print(f"{'='*50}")
        
        # Get projects
        success, response = self.run_test(
            "Get Projects",
            "GET",
            "projects",
            200
        )
        
        # Create test project
        wedding_date = (datetime.now() + timedelta(days=365)).strftime('%Y-%m-%d')
        success, response = self.run_test(
            "Create Project",
            "POST",
            "projects",
            200,
            data={
                "bride_name": "Jane Doe",
                "groom_name": "John Smith",
                "bride_email": "jane@test.com",
                "groom_email": "john@test.com",
                "wedding_date": wedding_date,
                "location": "Jakarta Convention Center",
                "target_budget": 500000000,
                "notes": "Test project for API testing"
            }
        )
        
        if success and response:
            self.project_id = response['id']
            print(f"   Created test project with ID: {self.project_id}")
            
            # Get specific project
            self.run_test(
                "Get Project Detail",
                "GET",
                f"projects/{self.project_id}",
                200
            )
        
        return success

    def test_budget_items(self):
        """Test budget items management"""
        print(f"\n{'='*50}")
        print("💰 TESTING BUDGET ITEMS")
        print(f"{'='*50}")
        
        if not self.project_id or not self.category_id:
            print("❌ Skipping budget items test - missing project_id or category_id")
            return False
        
        # Create budget item
        success, response = self.run_test(
            "Create Budget Item",
            "POST",
            "budget-items",
            200,
            data={
                "project_id": self.project_id,
                "category_id": self.category_id,
                "item_name": "Wedding Venue",
                "vendor_name": "Grand Ballroom Jakarta",
                "estimated_budget": 150000000,
                "realization": 140000000,
                "status": "Deal",
                "notes": "Main venue for ceremony and reception"
            }
        )
        
        if success and response:
            self.budget_item_id = response['id']
            print(f"   Created budget item with ID: {self.budget_item_id}")
            
            # Get budget items for project
            success, response = self.run_test(
                "Get Budget Items",
                "GET",
                f"budget-items?project_id={self.project_id}",
                200
            )
            if success:
                print(f"   Found {len(response)} budget items")
        
        return success

    def test_installments(self):
        """Test installment management"""
        print(f"\n{'='*50}")
        print("💳 TESTING INSTALLMENTS")
        print(f"{'='*50}")
        
        if not self.budget_item_id:
            print("❌ Skipping installments test - missing budget_item_id")
            return False
        
        # Create installment
        due_date = (datetime.now() + timedelta(days=30)).strftime('%Y-%m-%d')
        success, response = self.run_test(
            "Create Installment",
            "POST",
            "installments",
            200,
            data={
                "budget_item_id": self.budget_item_id,
                "amount": 70000000,
                "due_date": due_date,
                "description": "Down Payment 50%"
            }
        )
        
        if success and response:
            self.installment_id = response['id']
            print(f"   Created installment with ID: {self.installment_id}")
            
            # Get installments
            success, response = self.run_test(
                "Get Installments", 
                "GET",
                f"installments?budget_item_id={self.budget_item_id}",
                200
            )
            if success:
                print(f"   Found {len(response)} installments")
                
            # Mark installment as paid
            self.run_test(
                "Mark Installment Paid",
                "POST",
                f"installments/{self.installment_id}/pay",
                200
            )
        
        return success

    def test_logs(self):
        """Test system logs (leader only)"""
        print(f"\n{'='*50}")
        print("📋 TESTING LOGS")
        print(f"{'='*50}")
        
        # Get login logs
        success, response = self.run_test(
            "Get Login Logs",
            "GET",
            "logs/login",
            200
        )
        if success:
            print(f"   Found {len(response)} login log entries")
        
        # Get system logs
        success, response = self.run_test(
            "Get System Logs",
            "GET", 
            "logs/system",
            200
        )
        if success:
            print(f"   Found {len(response)} system log entries")
            
        return success

    def test_pdf_export(self):
        """Test PDF export functionality"""
        print(f"\n{'='*50}")
        print("📄 TESTING PDF EXPORT")
        print(f"{'='*50}")
        
        if not self.project_id:
            print("❌ Skipping PDF export test - missing project_id")
            return False
        
        # Test PDF export (should return binary data)
        url = f"{self.base_url}/projects/{self.project_id}/export-pdf"
        headers = {'Authorization': f'Bearer {self.token}'}
        
        self.tests_run += 1
        print(f"\n🔍 Testing PDF Export...")
        
        try:
            response = requests.get(url, headers=headers)
            success = response.status_code == 200 and 'application/pdf' in response.headers.get('content-type', '')
            
            if success:
                self.tests_passed += 1
                print(f"✅ Passed - PDF exported successfully ({len(response.content)} bytes)")
            else:
                print(f"❌ Failed - Status: {response.status_code}, Content-Type: {response.headers.get('content-type')}")
            
            return success
        except Exception as e:
            print(f"❌ Failed - Error: {str(e)}")
            return False

    def test_invitations(self):
        """Test invitation project CRUD operations"""
        print(f"\n{'='*50}")
        print("🎯 TESTING INVITATION PROJECTS")
        print(f"{'='*50}")
        
        # Test get all invitations
        success, response = self.run_test(
            "Get All Invitations",
            "GET",
            "invitations",
            200
        )
        
        if success:
            print(f"   Found {len(response)} existing invitation projects")
        
        # Test create invitation project (leader only)
        tomorrow = (datetime.now() + timedelta(days=30)).strftime('%Y-%m-%d')
        invitation_data = {
            "bride_groom_name": "Test John & Test Jane",
            "client_email": "testclient@example.com",
            "sangjit_date": tomorrow,
            "sangjit_place": "Test Grand Ballroom Jakarta",
            "target_pax": 150
        }
        
        success, response = self.run_test(
            "Create Invitation Project",
            "POST",
            "invitations",
            200,
            data=invitation_data
        )
        
        if success and 'id' in response:
            self.invitation_id = response['id']
            print(f"   Created invitation with ID: {self.invitation_id}")
            
            # Verify required fields
            if (response.get('bride_groom_name') == invitation_data['bride_groom_name'] and
                response.get('client_email') == invitation_data['client_email'] and
                response.get('target_pax') == invitation_data['target_pax']):
                print("   ✅ All fields saved correctly")
            else:
                print("   ❌ Fields not saved correctly")
        
        # Test get specific invitation
        if self.invitation_id:
            success, response = self.run_test(
                "Get Invitation Detail",
                "GET",
                f"invitations/{self.invitation_id}",
                200
            )
            
            if success:
                # Verify stats are calculated
                if 'total_rsvp' in response and 'total_attending' in response:
                    print(f"   ✅ Stats calculated - RSVPs: {response['total_rsvp']}, Attending: {response['total_attending']}")
        
        # Test update invitation project
        if self.invitation_id:
            update_data = {
                "bride_groom_name": "Updated John & Updated Jane",
                "client_email": "updated@example.com",
                "sangjit_date": tomorrow,
                "sangjit_place": "Updated Venue",
                "target_pax": 200
            }
            
            success, response = self.run_test(
                "Update Invitation Project",
                "PUT",
                f"invitations/{self.invitation_id}",
                200,
                data=update_data
            )
            
            if success and response.get('bride_groom_name') == update_data['bride_groom_name']:
                print("   ✅ Invitation updated successfully")

    def test_rsvps(self):
        """Test RSVP CRUD operations"""
        print(f"\n{'='*50}")
        print("🎯 TESTING RSVP MANAGEMENT")
        print(f"{'='*50}")
        
        if not self.invitation_id:
            print("❌ No invitation ID available for RSVP tests")
            return
        
        # Test create RSVP
        rsvp_data = {
            "invitation_id": self.invitation_id,
            "guest_name": "Michael Smith",
            "status": "Yes - 2 People",
            "no_table": 5,
            "description": "VIP guest with dietary restrictions"
        }
        
        success, response = self.run_test(
            "Create RSVP",
            "POST",
            f"invitations/{self.invitation_id}/rsvps",
            200,
            data=rsvp_data
        )
        
        if success and 'id' in response:
            self.rsvp_id = response['id']
            print(f"   Created RSVP with ID: {self.rsvp_id}")
            
            # Verify audit fields are populated
            if response.get('modify_by') and response.get('modify_date'):
                print(f"   ✅ Audit fields populated - Modified by: {response['modify_by']}")
            else:
                print("   ❌ Audit fields not populated correctly")
        
        # Test get RSVPs for invitation
        success, response = self.run_test(
            "Get RSVPs for Invitation",
            "GET",
            f"invitations/{self.invitation_id}/rsvps",
            200
        )
        
        if success:
            print(f"   Found {len(response)} RSVPs")
            if len(response) > 0:
                rsvp = response[0]
                # Verify RSVP structure
                required_fields = ['id', 'guest_name', 'status', 'no_table', 'submitted_at', 'modify_by', 'modify_date']
                missing_fields = [field for field in required_fields if field not in rsvp]
                if not missing_fields:
                    print("   ✅ RSVP structure is complete")
                else:
                    print(f"   ❌ Missing RSVP fields: {missing_fields}")
        
        # Test update RSVP
        if self.rsvp_id:
            update_data = {
                "guest_name": "Michael Smith Updated",
                "status": "Yes - 1 Person",
                "no_table": 8,
                "description": "Updated dietary restrictions"
            }
            
            success, response = self.run_test(
                "Update RSVP",
                "PUT",
                f"rsvps/{self.rsvp_id}",
                200,
                data=update_data
            )
            
            if success:
                # Verify update worked and audit fields updated
                if (response.get('guest_name') == update_data['guest_name'] and
                    response.get('status') == update_data['status'] and
                    response.get('modify_by') and response.get('modify_date')):
                    print("   ✅ RSVP updated with new audit trail")
                else:
                    print("   ❌ RSVP update or audit trail failed")
        
        # Test stats calculation after RSVP changes
        success, response = self.run_test(
            "Verify Stats After RSVP Update",
            "GET",
            f"invitations/{self.invitation_id}",
            200
        )
        
        if success:
            total_rsvp = response.get('total_rsvp', 0)
            total_attending = response.get('total_attending', 0)
            
            # We created 1 RSVP with "Yes - 1 Person" (after update)
            if total_rsvp == 1 and total_attending == 1:
                print(f"   ✅ Stats calculated correctly - RSVPs: {total_rsvp}, Attending: {total_attending}")
            else:
                print(f"   ⚠️  Stats calculation - RSVPs: {total_rsvp}, Attending: {total_attending}")
        
        # Test invalid status validation
        invalid_rsvp_data = {
            "invitation_id": self.invitation_id,
            "guest_name": "Invalid Status Guest",
            "status": "Invalid Status",
            "no_table": 1,
            "description": "This should fail"
        }
        
        success, response = self.run_test(
            "Create RSVP with Invalid Status",
            "POST",
            f"invitations/{self.invitation_id}/rsvps",
            400,  # Should fail with 400
            data=invalid_rsvp_data
        )
        
        if success:
            print("   ✅ Invalid status correctly rejected")
        
        # Test get all RSVPs (leader only)
        success, response = self.run_test(
            "Get All RSVPs (Leader Only)",
            "GET",
            "rsvps/all",
            200
        )
        
        if success:
            print(f"   Found {len(response)} total RSVPs across all projects")
    def cleanup(self):
        """Clean up test data"""
        print(f"\n{'='*50}")
        print("🧹 CLEANING UP TEST DATA")
        print(f"{'='*50}")
        
        # Delete test RSVP
        if self.rsvp_id:
            self.run_test(
                "Delete Test RSVP",
                "DELETE",
                f"rsvps/{self.rsvp_id}",
                200
            )
        
        # Delete test invitation project (cascades to RSVPs)
        if self.invitation_id:
            self.run_test(
                "Delete Test Invitation",
                "DELETE",
                f"invitations/{self.invitation_id}",
                200
            )
        
        # Delete test project (cascades to budget items and installments)
        if self.project_id:
            self.run_test(
                "Delete Test Project",
                "DELETE",
                f"projects/{self.project_id}",
                200
            )

    def run_all_tests(self):
        """Run all tests in sequence"""
        print(f"\n{'*'*60}")
        print("🎯 KNOTS WEDDING CRM - BACKEND API TESTING")
        print(f"{'*'*60}")
        print(f"Testing API: {self.base_url}")
        print(f"Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        
        # Core authentication test
        if not self.test_login():
            print("\n❌ Login failed, stopping all tests")
            return False
            
        self.test_auth_me()
        
        # Test all modules
        self.test_categories()
        self.test_users_management()
        self.test_projects()
        self.test_budget_items()
        self.test_installments()
        self.test_logs()
        self.test_pdf_export()
        
        # Test new invitation/RSVP module
        self.test_invitations()
        self.test_rsvps()
        
        # Cleanup
        self.cleanup()
        
        # Print final results
        print(f"\n{'='*60}")
        print("📊 FINAL TEST RESULTS")
        print(f"{'='*60}")
        print(f"Tests Run: {self.tests_run}")
        print(f"Tests Passed: {self.tests_passed}")
        print(f"Tests Failed: {self.tests_run - self.tests_passed}")
        print(f"Success Rate: {(self.tests_passed/self.tests_run*100):.1f}%")
        
        if self.tests_passed == self.tests_run:
            print("🎉 ALL TESTS PASSED!")
            return True
        else:
            print("⚠️  SOME TESTS FAILED")
            return False

def main():
    tester = WeddingCRMTester()
    success = tester.run_all_tests()
    return 0 if success else 1

if __name__ == "__main__":
    sys.exit(main())