"""
Test suite for Wedding Finance CRM - New Features (Iteration 4)
Features tested:
1. Numeric status field (0=Active, 1=Finish, 2=Pending) for projects and invitations
2. Client login restriction - only allow if at least one project/invitation has status=0
3. Auto-generate budget items on project creation (50 items from all category+subcategory combos)
4. Budget items accept empty item_name
5. GET /api/auth/client-access only returns active (status=0) projects/invitations
"""

import pytest
import requests
import os
import uuid

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', 'https://wedding-finance-hub-1.preview.emergentagent.com')

# Test credentials
LEADER_EMAIL = "admin@knots.com"
LEADER_PASSWORD = "admin123"
CLIENT_EMAIL = "client@knots.com"
CLIENT_PASSWORD = "client123"


class TestAuth:
    """Authentication and token management"""
    
    @pytest.fixture(scope="class")
    def leader_token(self):
        """Get leader authentication token"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": LEADER_EMAIL,
            "password": LEADER_PASSWORD
        })
        assert response.status_code == 200, f"Leader login failed: {response.text}"
        return response.json()["token"]
    
    @pytest.fixture(scope="class")
    def client_token(self):
        """Get client authentication token"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": CLIENT_EMAIL,
            "password": CLIENT_PASSWORD
        })
        if response.status_code == 403:
            pytest.skip("Client login blocked - no active projects")
        assert response.status_code == 200, f"Client login failed: {response.text}"
        return response.json()["token"]


class TestProjectStatusField:
    """Test project status field (0=Active, 1=Finish, 2=Pending)"""
    
    @pytest.fixture(scope="class")
    def leader_token(self):
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": LEADER_EMAIL,
            "password": LEADER_PASSWORD
        })
        assert response.status_code == 200
        return response.json()["token"]
    
    def test_get_projects_returns_integer_status(self, leader_token):
        """GET /api/projects returns projects with integer status (0/1/2)"""
        response = requests.get(
            f"{BASE_URL}/api/projects",
            headers={"Authorization": f"Bearer {leader_token}"}
        )
        assert response.status_code == 200
        projects = response.json()
        assert len(projects) > 0, "No projects found"
        
        for project in projects:
            assert "status" in project, f"Project {project['id']} missing status field"
            assert isinstance(project["status"], int), f"Status should be int, got {type(project['status'])}"
            assert project["status"] in [0, 1, 2], f"Invalid status value: {project['status']}"
        print(f"PASS: All {len(projects)} projects have valid integer status")
    
    def test_create_project_with_default_status(self, leader_token):
        """POST /api/projects creates project with default status=0"""
        unique_id = str(uuid.uuid4())[:8]
        project_data = {
            "bride_name": f"TEST_Bride_{unique_id}",
            "groom_name": f"TEST_Groom_{unique_id}",
            "bride_email": f"test_bride_{unique_id}@test.com",
            "groom_email": f"test_groom_{unique_id}@test.com",
            "wedding_date": "2026-12-25",
            "location": "Test Venue",
            "target_budget": 100000000,
            "event_category": "Wedding Planner"
        }
        
        response = requests.post(
            f"{BASE_URL}/api/projects",
            json=project_data,
            headers={"Authorization": f"Bearer {leader_token}"}
        )
        assert response.status_code == 200, f"Create project failed: {response.text}"
        
        project = response.json()
        assert project["status"] == 0, f"Default status should be 0, got {project['status']}"
        print(f"PASS: Project created with default status=0, ID: {project['id']}")
        
        # Cleanup
        requests.delete(
            f"{BASE_URL}/api/projects/{project['id']}",
            headers={"Authorization": f"Bearer {leader_token}"}
        )
    
    def test_create_project_with_explicit_status(self, leader_token):
        """POST /api/projects creates project with explicit status value"""
        unique_id = str(uuid.uuid4())[:8]
        
        for status_value in [0, 1, 2]:
            project_data = {
                "bride_name": f"TEST_Bride_{unique_id}_{status_value}",
                "groom_name": f"TEST_Groom_{unique_id}_{status_value}",
                "bride_email": f"test_bride_{unique_id}_{status_value}@test.com",
                "groom_email": f"test_groom_{unique_id}_{status_value}@test.com",
                "wedding_date": "2026-12-25",
                "location": "Test Venue",
                "target_budget": 100000000,
                "event_category": "Wedding Planner",
                "status": status_value
            }
            
            response = requests.post(
                f"{BASE_URL}/api/projects",
                json=project_data,
                headers={"Authorization": f"Bearer {leader_token}"}
            )
            assert response.status_code == 200, f"Create project with status={status_value} failed"
            
            project = response.json()
            assert project["status"] == status_value, f"Expected status={status_value}, got {project['status']}"
            print(f"PASS: Project created with status={status_value}")
            
            # Cleanup
            requests.delete(
                f"{BASE_URL}/api/projects/{project['id']}",
                headers={"Authorization": f"Bearer {leader_token}"}
            )
    
    def test_update_project_status(self, leader_token):
        """PUT /api/projects/:id updates status field properly"""
        # First get an existing project
        response = requests.get(
            f"{BASE_URL}/api/projects",
            headers={"Authorization": f"Bearer {leader_token}"}
        )
        assert response.status_code == 200
        projects = response.json()
        assert len(projects) > 0, "No projects to test"
        
        project = projects[0]
        original_status = project["status"]
        new_status = 1 if original_status != 1 else 2
        
        # Update project status
        update_data = {
            "bride_name": project["bride_name"],
            "groom_name": project["groom_name"],
            "bride_email": project["bride_email"],
            "groom_email": project["groom_email"],
            "wedding_date": project["wedding_date"],
            "location": project["location"],
            "target_budget": project["target_budget"],
            "event_category": project.get("event_category", "Wedding Planner"),
            "status": new_status
        }
        
        response = requests.put(
            f"{BASE_URL}/api/projects/{project['id']}",
            json=update_data,
            headers={"Authorization": f"Bearer {leader_token}"}
        )
        assert response.status_code == 200, f"Update failed: {response.text}"
        
        updated = response.json()
        assert updated["status"] == new_status, f"Status not updated: expected {new_status}, got {updated['status']}"
        print(f"PASS: Project status updated from {original_status} to {new_status}")
        
        # Restore original status
        update_data["status"] = original_status
        requests.put(
            f"{BASE_URL}/api/projects/{project['id']}",
            json=update_data,
            headers={"Authorization": f"Bearer {leader_token}"}
        )


class TestInvitationStatusField:
    """Test invitation status field (0=Active, 1=Finish, 2=Pending)"""
    
    @pytest.fixture(scope="class")
    def leader_token(self):
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": LEADER_EMAIL,
            "password": LEADER_PASSWORD
        })
        assert response.status_code == 200
        return response.json()["token"]
    
    def test_create_invitation_with_status(self, leader_token):
        """POST /api/invitations creates invitation with status field"""
        unique_id = str(uuid.uuid4())[:8]
        invitation_data = {
            "bride_groom_name": f"TEST_Couple_{unique_id}",
            "client_email": f"test_client_{unique_id}@test.com",
            "sangjit_date": "2026-12-25",
            "sangjit_place": "Test Venue",
            "target_pax": 100,
            "status": 2  # Pending
        }
        
        response = requests.post(
            f"{BASE_URL}/api/invitations",
            json=invitation_data,
            headers={"Authorization": f"Bearer {leader_token}"}
        )
        assert response.status_code == 200, f"Create invitation failed: {response.text}"
        
        invitation = response.json()
        assert invitation["status"] == 2, f"Expected status=2, got {invitation['status']}"
        print(f"PASS: Invitation created with status=2 (Pending)")
        
        # Cleanup
        requests.delete(
            f"{BASE_URL}/api/invitations/{invitation['id']}",
            headers={"Authorization": f"Bearer {leader_token}"}
        )
    
    def test_update_invitation_status(self, leader_token):
        """PUT /api/invitations/:id updates invitation status field"""
        # Create a test invitation
        unique_id = str(uuid.uuid4())[:8]
        invitation_data = {
            "bride_groom_name": f"TEST_Couple_{unique_id}",
            "client_email": f"test_client_{unique_id}@test.com",
            "sangjit_date": "2026-12-25",
            "sangjit_place": "Test Venue",
            "target_pax": 100,
            "status": 0
        }
        
        response = requests.post(
            f"{BASE_URL}/api/invitations",
            json=invitation_data,
            headers={"Authorization": f"Bearer {leader_token}"}
        )
        assert response.status_code == 200
        invitation = response.json()
        
        # Update status to Finish (1)
        invitation_data["status"] = 1
        response = requests.put(
            f"{BASE_URL}/api/invitations/{invitation['id']}",
            json=invitation_data,
            headers={"Authorization": f"Bearer {leader_token}"}
        )
        assert response.status_code == 200
        
        updated = response.json()
        assert updated["status"] == 1, f"Expected status=1, got {updated['status']}"
        print(f"PASS: Invitation status updated to 1 (Finish)")
        
        # Cleanup
        requests.delete(
            f"{BASE_URL}/api/invitations/{invitation['id']}",
            headers={"Authorization": f"Bearer {leader_token}"}
        )


class TestClientLoginRestriction:
    """Test client login restriction based on active projects/invitations"""
    
    @pytest.fixture(scope="class")
    def leader_token(self):
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": LEADER_EMAIL,
            "password": LEADER_PASSWORD
        })
        assert response.status_code == 200
        return response.json()["token"]
    
    def test_client_login_blocked_when_no_active_projects(self, leader_token):
        """Client login blocked if all projects have status != 0 (return 403)"""
        # Get all projects for client@knots.com
        response = requests.get(
            f"{BASE_URL}/api/projects",
            headers={"Authorization": f"Bearer {leader_token}"}
        )
        assert response.status_code == 200
        projects = response.json()
        
        # Find projects where client@knots.com is bride or groom
        client_projects = [p for p in projects if 
                          p["bride_email"] == CLIENT_EMAIL or p["groom_email"] == CLIENT_EMAIL]
        
        if not client_projects:
            pytest.skip("No projects found for client@knots.com")
        
        # Store original statuses
        original_statuses = {p["id"]: p["status"] for p in client_projects}
        
        try:
            # Set all client projects to status=1 (Finish)
            for project in client_projects:
                update_data = {
                    "bride_name": project["bride_name"],
                    "groom_name": project["groom_name"],
                    "bride_email": project["bride_email"],
                    "groom_email": project["groom_email"],
                    "wedding_date": project["wedding_date"],
                    "location": project["location"],
                    "target_budget": project["target_budget"],
                    "event_category": project.get("event_category", "Wedding Planner"),
                    "status": 1  # Finish
                }
                requests.put(
                    f"{BASE_URL}/api/projects/{project['id']}",
                    json=update_data,
                    headers={"Authorization": f"Bearer {leader_token}"}
                )
            
            # Try to login as client - should get 403
            response = requests.post(f"{BASE_URL}/api/auth/login", json={
                "email": CLIENT_EMAIL,
                "password": CLIENT_PASSWORD
            })
            
            assert response.status_code == 403, f"Expected 403, got {response.status_code}: {response.text}"
            print("PASS: Client login correctly blocked when no active projects (403)")
            
        finally:
            # Restore original statuses
            for project in client_projects:
                update_data = {
                    "bride_name": project["bride_name"],
                    "groom_name": project["groom_name"],
                    "bride_email": project["bride_email"],
                    "groom_email": project["groom_email"],
                    "wedding_date": project["wedding_date"],
                    "location": project["location"],
                    "target_budget": project["target_budget"],
                    "event_category": project.get("event_category", "Wedding Planner"),
                    "status": original_statuses[project["id"]]
                }
                requests.put(
                    f"{BASE_URL}/api/projects/{project['id']}",
                    json=update_data,
                    headers={"Authorization": f"Bearer {leader_token}"}
                )
    
    def test_client_login_allowed_with_active_project(self, leader_token):
        """Client login allowed when at least one project has status=0"""
        # Ensure at least one project is active
        response = requests.get(
            f"{BASE_URL}/api/projects",
            headers={"Authorization": f"Bearer {leader_token}"}
        )
        projects = response.json()
        client_projects = [p for p in projects if 
                          p["bride_email"] == CLIENT_EMAIL or p["groom_email"] == CLIENT_EMAIL]
        
        if not client_projects:
            pytest.skip("No projects found for client@knots.com")
        
        # Ensure first project is active
        project = client_projects[0]
        if project["status"] != 0:
            update_data = {
                "bride_name": project["bride_name"],
                "groom_name": project["groom_name"],
                "bride_email": project["bride_email"],
                "groom_email": project["groom_email"],
                "wedding_date": project["wedding_date"],
                "location": project["location"],
                "target_budget": project["target_budget"],
                "event_category": project.get("event_category", "Wedding Planner"),
                "status": 0
            }
            requests.put(
                f"{BASE_URL}/api/projects/{project['id']}",
                json=update_data,
                headers={"Authorization": f"Bearer {leader_token}"}
            )
        
        # Login should succeed
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": CLIENT_EMAIL,
            "password": CLIENT_PASSWORD
        })
        assert response.status_code == 200, f"Client login should succeed: {response.text}"
        print("PASS: Client login allowed with active project")


class TestAutoGenerateBudgetItems:
    """Test auto-generation of budget items on project creation"""
    
    @pytest.fixture(scope="class")
    def leader_token(self):
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": LEADER_EMAIL,
            "password": LEADER_PASSWORD
        })
        assert response.status_code == 200
        return response.json()["token"]
    
    def test_auto_generate_budget_items_on_project_creation(self, leader_token):
        """Auto-generate budget items on project creation - should create 50 items"""
        # First, count total subcategories
        response = requests.get(
            f"{BASE_URL}/api/subcategories",
            headers={"Authorization": f"Bearer {leader_token}"}
        )
        assert response.status_code == 200
        subcategories = response.json()
        expected_items = len(subcategories)
        print(f"Total subcategories in system: {expected_items}")
        
        # Create a new project
        unique_id = str(uuid.uuid4())[:8]
        project_data = {
            "bride_name": f"TEST_AutoGen_Bride_{unique_id}",
            "groom_name": f"TEST_AutoGen_Groom_{unique_id}",
            "bride_email": f"test_autogen_bride_{unique_id}@test.com",
            "groom_email": f"test_autogen_groom_{unique_id}@test.com",
            "wedding_date": "2026-12-25",
            "location": "Test Venue",
            "target_budget": 100000000,
            "event_category": "Wedding Planner"
        }
        
        response = requests.post(
            f"{BASE_URL}/api/projects",
            json=project_data,
            headers={"Authorization": f"Bearer {leader_token}"}
        )
        assert response.status_code == 200, f"Create project failed: {response.text}"
        project = response.json()
        project_id = project["id"]
        
        try:
            # Get budget items for the new project
            response = requests.get(
                f"{BASE_URL}/api/budget-items?project_id={project_id}",
                headers={"Authorization": f"Bearer {leader_token}"}
            )
            assert response.status_code == 200
            budget_items = response.json()
            
            # Should have one item per subcategory (50 items based on requirements)
            assert len(budget_items) == expected_items, \
                f"Expected {expected_items} auto-generated items, got {len(budget_items)}"
            
            # Verify items have correct structure
            for item in budget_items:
                assert item["project_id"] == project_id
                assert item["category_id"] != ""
                assert item["subcategory_id"] != ""
                assert item["item_name"] == ""  # item_name should be empty
                assert item["estimated_budget"] == 0
                assert item["realization"] == 0
                assert item["status"] == "Screening"
            
            print(f"PASS: Auto-generated {len(budget_items)} budget items for new project")
            
        finally:
            # Cleanup
            requests.delete(
                f"{BASE_URL}/api/projects/{project_id}",
                headers={"Authorization": f"Bearer {leader_token}"}
            )


class TestBudgetItemsNoItemName:
    """Test that budget items work without item_name field"""
    
    @pytest.fixture(scope="class")
    def leader_token(self):
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": LEADER_EMAIL,
            "password": LEADER_PASSWORD
        })
        assert response.status_code == 200
        return response.json()["token"]
    
    def test_create_budget_item_with_empty_item_name(self, leader_token):
        """POST /api/budget-items accepts empty item_name"""
        # Get a project
        response = requests.get(
            f"{BASE_URL}/api/projects",
            headers={"Authorization": f"Bearer {leader_token}"}
        )
        projects = response.json()
        assert len(projects) > 0
        project_id = projects[0]["id"]
        
        # Get categories
        response = requests.get(
            f"{BASE_URL}/api/categories",
            headers={"Authorization": f"Bearer {leader_token}"}
        )
        categories = response.json()
        assert len(categories) > 0
        category_id = categories[0]["id"]
        
        # Create budget item with empty item_name
        item_data = {
            "project_id": project_id,
            "category_id": category_id,
            "subcategory_id": "",
            "item_name": "",  # Empty item_name
            "vendor_name": "Test Vendor",
            "estimated_budget": 5000000,
            "realization": 0,
            "status": "Screening"
        }
        
        response = requests.post(
            f"{BASE_URL}/api/budget-items",
            json=item_data,
            headers={"Authorization": f"Bearer {leader_token}"}
        )
        assert response.status_code == 200, f"Create budget item failed: {response.text}"
        
        item = response.json()
        assert item["item_name"] == "", "item_name should be empty"
        print(f"PASS: Budget item created with empty item_name, ID: {item['id']}")
        
        # Cleanup
        requests.delete(
            f"{BASE_URL}/api/budget-items/{item['id']}",
            headers={"Authorization": f"Bearer {leader_token}"}
        )


class TestClientAccessEndpoint:
    """Test /api/auth/client-access returns only active projects/invitations"""
    
    @pytest.fixture(scope="class")
    def leader_token(self):
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": LEADER_EMAIL,
            "password": LEADER_PASSWORD
        })
        assert response.status_code == 200
        return response.json()["token"]
    
    @pytest.fixture(scope="class")
    def client_token(self, leader_token):
        # Ensure client has at least one active project
        response = requests.get(
            f"{BASE_URL}/api/projects",
            headers={"Authorization": f"Bearer {leader_token}"}
        )
        projects = response.json()
        client_projects = [p for p in projects if 
                          p["bride_email"] == CLIENT_EMAIL or p["groom_email"] == CLIENT_EMAIL]
        
        if client_projects and client_projects[0]["status"] != 0:
            project = client_projects[0]
            update_data = {
                "bride_name": project["bride_name"],
                "groom_name": project["groom_name"],
                "bride_email": project["bride_email"],
                "groom_email": project["groom_email"],
                "wedding_date": project["wedding_date"],
                "location": project["location"],
                "target_budget": project["target_budget"],
                "event_category": project.get("event_category", "Wedding Planner"),
                "status": 0
            }
            requests.put(
                f"{BASE_URL}/api/projects/{project['id']}",
                json=update_data,
                headers={"Authorization": f"Bearer {leader_token}"}
            )
        
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": CLIENT_EMAIL,
            "password": CLIENT_PASSWORD
        })
        if response.status_code != 200:
            pytest.skip("Client login failed")
        return response.json()["token"]
    
    def test_client_access_returns_only_active_projects(self, client_token, leader_token):
        """GET /api/auth/client-access only returns active (status=0) projects/invitations"""
        response = requests.get(
            f"{BASE_URL}/api/auth/client-access",
            headers={"Authorization": f"Bearer {client_token}"}
        )
        assert response.status_code == 200
        
        data = response.json()
        assert "has_projects" in data
        assert "has_invitations" in data
        assert "projects" in data
        assert "invitations" in data
        
        # All returned projects should be active (status=0)
        # Note: The endpoint only returns id, bride_name, groom_name - not status
        # But we can verify by checking against the full projects list
        
        if data["projects"]:
            project_ids = [p["id"] for p in data["projects"]]
            
            # Get full project details
            for pid in project_ids:
                response = requests.get(
                    f"{BASE_URL}/api/projects/{pid}",
                    headers={"Authorization": f"Bearer {leader_token}"}
                )
                if response.status_code == 200:
                    project = response.json()
                    assert project["status"] == 0, \
                        f"client-access returned non-active project {pid} with status={project['status']}"
        
        print(f"PASS: client-access returns only active projects. has_projects={data['has_projects']}, has_invitations={data['has_invitations']}")


class TestCategoriesSeeded:
    """Test that new categories are seeded correctly"""
    
    @pytest.fixture(scope="class")
    def leader_token(self):
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": LEADER_EMAIL,
            "password": LEADER_PASSWORD
        })
        assert response.status_code == 200
        return response.json()["token"]
    
    def test_nine_categories_exist(self, leader_token):
        """Verify 9 categories exist: BRIDE, GROOM, HOLY MATRIMONY, RECEPTION, etc."""
        expected_categories = [
            "BRIDE", "GROOM", "HOLY MATRIMONY", "RECEPTION",
            "MOM OF GROOM", "SISTER OF GROOM", "FATHER OF GROOM",
            "BROTHER OF GROOM", "OTHERS"
        ]
        
        response = requests.get(
            f"{BASE_URL}/api/categories",
            headers={"Authorization": f"Bearer {leader_token}"}
        )
        assert response.status_code == 200
        categories = response.json()
        
        category_names = [c["name"] for c in categories]
        
        for expected in expected_categories:
            assert expected in category_names, f"Missing category: {expected}"
        
        print(f"PASS: All 9 expected categories exist: {category_names}")
    
    def test_subcategories_count(self, leader_token):
        """Verify approximately 50 subcategories exist"""
        response = requests.get(
            f"{BASE_URL}/api/subcategories",
            headers={"Authorization": f"Bearer {leader_token}"}
        )
        assert response.status_code == 200
        subcategories = response.json()
        
        # Should have around 50 subcategories based on the seeded data
        assert len(subcategories) >= 45, f"Expected ~50 subcategories, got {len(subcategories)}"
        print(f"PASS: {len(subcategories)} subcategories exist")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
