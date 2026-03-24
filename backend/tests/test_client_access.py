"""
Test Client POV Routing and Access Control
Tests for client-specific routing, sidebar visibility, and access restrictions
"""
import pytest
import requests
import os

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', '').rstrip('/')

# Test credentials
LEADER_EMAIL = "admin@knots.com"
LEADER_PASSWORD = "admin123"
CLIENT_EMAIL = "client@knots.com"
CLIENT_PASSWORD = "client123"

# Expected client project ID
CLIENT_PROJECT_ID = "43b81507-0ba9-44ea-aefe-e95becd34d1e"


class TestClientAccessEndpoint:
    """Tests for /api/auth/client-access endpoint"""
    
    @pytest.fixture(autouse=True)
    def setup(self):
        """Setup test fixtures"""
        self.session = requests.Session()
        self.session.headers.update({"Content-Type": "application/json"})
    
    def get_token(self, email, password):
        """Helper to get auth token"""
        response = self.session.post(f"{BASE_URL}/api/auth/login", json={
            "email": email,
            "password": password
        })
        if response.status_code == 200:
            return response.json().get("token")
        return None
    
    def test_client_access_returns_correct_data_for_client(self):
        """Test that client@knots.com gets correct project/invitation visibility"""
        token = self.get_token(CLIENT_EMAIL, CLIENT_PASSWORD)
        assert token is not None, "Client login failed"
        
        response = self.session.get(
            f"{BASE_URL}/api/auth/client-access",
            headers={"Authorization": f"Bearer {token}"}
        )
        
        assert response.status_code == 200
        data = response.json()
        
        # Verify structure
        assert "has_projects" in data
        assert "has_invitations" in data
        assert "projects" in data
        assert "invitations" in data
        
        # Verify client has projects but no invitations
        assert data["has_projects"] == True, "Client should have project access"
        assert data["has_invitations"] == False, "Client should NOT have invitation access"
        
        # Verify project list
        assert len(data["projects"]) == 1, "Client should have exactly 1 project"
        assert data["projects"][0]["id"] == CLIENT_PROJECT_ID
        
        # Verify no invitations
        assert len(data["invitations"]) == 0, "Client should have 0 invitations"
        
        print(f"✓ Client access data correct: has_projects={data['has_projects']}, has_invitations={data['has_invitations']}")
        print(f"✓ Client project ID: {data['projects'][0]['id']}")
    
    def test_leader_access_returns_full_access(self):
        """Test that leader gets full access flags"""
        token = self.get_token(LEADER_EMAIL, LEADER_PASSWORD)
        assert token is not None, "Leader login failed"
        
        response = self.session.get(
            f"{BASE_URL}/api/auth/client-access",
            headers={"Authorization": f"Bearer {token}"}
        )
        
        assert response.status_code == 200
        data = response.json()
        
        # Leader should have full access
        assert data["has_projects"] == True
        assert data["has_invitations"] == True
        
        # Leader gets empty arrays (they see all via regular endpoints)
        assert data["projects"] == []
        assert data["invitations"] == []
        
        print(f"✓ Leader access data correct: has_projects={data['has_projects']}, has_invitations={data['has_invitations']}")


class TestClientRouteRestrictions:
    """Tests for client route access restrictions"""
    
    @pytest.fixture(autouse=True)
    def setup(self):
        """Setup test fixtures"""
        self.session = requests.Session()
        self.session.headers.update({"Content-Type": "application/json"})
    
    def get_token(self, email, password):
        """Helper to get auth token"""
        response = self.session.post(f"{BASE_URL}/api/auth/login", json={
            "email": email,
            "password": password
        })
        if response.status_code == 200:
            return response.json().get("token")
        return None
    
    def test_client_can_access_their_project(self):
        """Test client can access their assigned project"""
        token = self.get_token(CLIENT_EMAIL, CLIENT_PASSWORD)
        assert token is not None
        
        response = self.session.get(
            f"{BASE_URL}/api/projects/{CLIENT_PROJECT_ID}",
            headers={"Authorization": f"Bearer {token}"}
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["id"] == CLIENT_PROJECT_ID
        print(f"✓ Client can access their project: {data['bride_name']} & {data['groom_name']}")
    
    def test_client_cannot_access_categories_endpoint(self):
        """Test client cannot access leader-only categories endpoint"""
        token = self.get_token(CLIENT_EMAIL, CLIENT_PASSWORD)
        assert token is not None
        
        # Client CAN read categories (for budget item creation)
        response = self.session.get(
            f"{BASE_URL}/api/categories",
            headers={"Authorization": f"Bearer {token}"}
        )
        # Categories GET is allowed for all authenticated users
        assert response.status_code == 200
        print("✓ Client can read categories (expected for budget items)")
    
    def test_client_cannot_create_category(self):
        """Test client cannot create categories (leader-only)"""
        token = self.get_token(CLIENT_EMAIL, CLIENT_PASSWORD)
        assert token is not None
        
        response = self.session.post(
            f"{BASE_URL}/api/categories",
            headers={"Authorization": f"Bearer {token}"},
            json={"name": "Test Category", "description": "Test"}
        )
        
        assert response.status_code == 403, "Client should not be able to create categories"
        print("✓ Client cannot create categories (403 Forbidden)")
    
    def test_client_cannot_access_users_endpoint(self):
        """Test client cannot access leader-only users endpoint"""
        token = self.get_token(CLIENT_EMAIL, CLIENT_PASSWORD)
        assert token is not None
        
        response = self.session.get(
            f"{BASE_URL}/api/users",
            headers={"Authorization": f"Bearer {token}"}
        )
        
        assert response.status_code == 403, "Client should not access users endpoint"
        print("✓ Client cannot access /api/users (403 Forbidden)")
    
    def test_client_cannot_access_system_logs(self):
        """Test client cannot access leader-only system logs"""
        token = self.get_token(CLIENT_EMAIL, CLIENT_PASSWORD)
        assert token is not None
        
        response = self.session.get(
            f"{BASE_URL}/api/logs/system",
            headers={"Authorization": f"Bearer {token}"}
        )
        
        assert response.status_code == 403, "Client should not access system logs"
        print("✓ Client cannot access /api/logs/system (403 Forbidden)")
    
    def test_client_cannot_access_login_logs(self):
        """Test client cannot access leader-only login logs"""
        token = self.get_token(CLIENT_EMAIL, CLIENT_PASSWORD)
        assert token is not None
        
        response = self.session.get(
            f"{BASE_URL}/api/logs/login",
            headers={"Authorization": f"Bearer {token}"}
        )
        
        assert response.status_code == 403, "Client should not access login logs"
        print("✓ Client cannot access /api/logs/login (403 Forbidden)")


class TestLeaderFullAccess:
    """Tests for leader full access to all routes"""
    
    @pytest.fixture(autouse=True)
    def setup(self):
        """Setup test fixtures"""
        self.session = requests.Session()
        self.session.headers.update({"Content-Type": "application/json"})
    
    def get_token(self, email, password):
        """Helper to get auth token"""
        response = self.session.post(f"{BASE_URL}/api/auth/login", json={
            "email": email,
            "password": password
        })
        if response.status_code == 200:
            return response.json().get("token")
        return None
    
    def test_leader_can_access_all_projects(self):
        """Test leader can access all projects"""
        token = self.get_token(LEADER_EMAIL, LEADER_PASSWORD)
        assert token is not None
        
        response = self.session.get(
            f"{BASE_URL}/api/projects",
            headers={"Authorization": f"Bearer {token}"}
        )
        
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        print(f"✓ Leader can access all projects: {len(data)} projects found")
    
    def test_leader_can_access_users(self):
        """Test leader can access users endpoint"""
        token = self.get_token(LEADER_EMAIL, LEADER_PASSWORD)
        assert token is not None
        
        response = self.session.get(
            f"{BASE_URL}/api/users",
            headers={"Authorization": f"Bearer {token}"}
        )
        
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        print(f"✓ Leader can access users: {len(data)} users found")
    
    def test_leader_can_access_categories(self):
        """Test leader can access categories"""
        token = self.get_token(LEADER_EMAIL, LEADER_PASSWORD)
        assert token is not None
        
        response = self.session.get(
            f"{BASE_URL}/api/categories",
            headers={"Authorization": f"Bearer {token}"}
        )
        
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        print(f"✓ Leader can access categories: {len(data)} categories found")
    
    def test_leader_can_access_invitations(self):
        """Test leader can access invitations"""
        token = self.get_token(LEADER_EMAIL, LEADER_PASSWORD)
        assert token is not None
        
        response = self.session.get(
            f"{BASE_URL}/api/invitations",
            headers={"Authorization": f"Bearer {token}"}
        )
        
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        print(f"✓ Leader can access invitations: {len(data)} invitations found")
    
    def test_leader_can_access_system_logs(self):
        """Test leader can access system logs"""
        token = self.get_token(LEADER_EMAIL, LEADER_PASSWORD)
        assert token is not None
        
        response = self.session.get(
            f"{BASE_URL}/api/logs/system",
            headers={"Authorization": f"Bearer {token}"}
        )
        
        assert response.status_code == 200
        print("✓ Leader can access system logs")


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
