#!/usr/bin/env python3
"""
Create test data for Budget Breakdown table view testing
"""

import requests
import sys
from datetime import datetime, timedelta

class TestDataCreator:
    def __init__(self, base_url="https://wedding-finance-hub-1.preview.emergentagent.com/api"):
        self.base_url = base_url
        self.token = None
        self.project_id = None
        self.categories = {}

    def login(self):
        """Login with leader credentials"""
        url = f"{self.base_url}/auth/login"
        data = {"email": "admin@knots.com", "password": "admin123"}
        
        try:
            response = requests.post(url, json=data)
            if response.status_code == 200:
                result = response.json()
                self.token = result['token']
                print("✅ Login successful")
                return True
            else:
                print(f"❌ Login failed: {response.status_code}")
                return False
        except Exception as e:
            print(f"❌ Login error: {str(e)}")
            return False

    def get_categories(self):
        """Get existing categories"""
        url = f"{self.base_url}/categories"
        headers = {'Authorization': f'Bearer {self.token}'}
        
        try:
            response = requests.get(url, headers=headers)
            if response.status_code == 200:
                categories = response.json()
                for cat in categories:
                    self.categories[cat['name']] = cat['id']
                print(f"✅ Found {len(categories)} categories")
                return True
            else:
                print(f"❌ Failed to get categories: {response.status_code}")
                return False
        except Exception as e:
            print(f"❌ Categories error: {str(e)}")
            return False

    def create_project(self):
        """Create a test project"""
        url = f"{self.base_url}/projects"
        headers = {'Authorization': f'Bearer {self.token}', 'Content-Type': 'application/json'}
        
        wedding_date = (datetime.now() + timedelta(days=180)).strftime('%Y-%m-%d')
        data = {
            "bride_name": "Sarah",
            "groom_name": "Michael",
            "bride_email": "sarah@example.com",
            "groom_email": "michael@example.com",
            "wedding_date": wedding_date,
            "location": "Grand Ballroom Jakarta",
            "target_budget": 800000000,
            "notes": "Test project for Budget Breakdown table view testing"
        }
        
        try:
            response = requests.post(url, json=data, headers=headers)
            if response.status_code == 200:
                result = response.json()
                self.project_id = result['id']
                print(f"✅ Created project: {data['bride_name']} & {data['groom_name']} (ID: {self.project_id})")
                return True
            else:
                print(f"❌ Failed to create project: {response.status_code}")
                return False
        except Exception as e:
            print(f"❌ Project creation error: {str(e)}")
            return False

    def create_budget_items(self):
        """Create test budget items in different categories"""
        url = f"{self.base_url}/budget-items"
        headers = {'Authorization': f'Bearer {self.token}', 'Content-Type': 'application/json'}
        
        # Test budget items as mentioned in agent context
        budget_items = [
            {
                "item_name": "Wedding Dress",
                "category": "Bride",
                "vendor_name": "Vera Wang Boutique",
                "estimated_budget": 50000000,
                "realization": 45000000,
                "status": "Deal",
                "timeline_start": (datetime.now() + timedelta(days=30)).strftime('%Y-%m-%d'),
                "timeline_end": (datetime.now() + timedelta(days=60)).strftime('%Y-%m-%d'),
                "notes": "Custom designed wedding dress"
            },
            {
                "item_name": "Black Suit",
                "category": "Groom",
                "vendor_name": "Hugo Boss",
                "estimated_budget": 15000000,
                "realization": 12000000,
                "status": "Progress",
                "timeline_start": (datetime.now() + timedelta(days=45)).strftime('%Y-%m-%d'),
                "timeline_end": (datetime.now() + timedelta(days=75)).strftime('%Y-%m-%d'),
                "notes": "Tailored black tuxedo"
            },
            {
                "item_name": "Hotel Accommodation",
                "category": "Venue",
                "vendor_name": "Grand Hyatt Jakarta",
                "estimated_budget": 80000000,
                "realization": 75000000,
                "status": "Screening",
                "timeline_start": (datetime.now() + timedelta(days=170)).strftime('%Y-%m-%d'),
                "timeline_end": (datetime.now() + timedelta(days=185)).strftime('%Y-%m-%d'),
                "notes": "Guest accommodation for 3 nights"
            },
            {
                "item_name": "Wedding Cake",
                "category": "Catering",
                "vendor_name": "Sweet Dreams Bakery",
                "estimated_budget": 8000000,
                "realization": 7500000,
                "status": "Done",
                "timeline_start": (datetime.now() + timedelta(days=160)).strftime('%Y-%m-%d'),
                "timeline_end": (datetime.now() + timedelta(days=180)).strftime('%Y-%m-%d'),
                "notes": "3-tier vanilla and chocolate cake"
            },
            {
                "item_name": "Photography Package",
                "category": "Documentation",
                "vendor_name": "Moments Studio",
                "estimated_budget": 25000000,
                "realization": 22000000,
                "status": "Deal",
                "timeline_start": (datetime.now() + timedelta(days=175)).strftime('%Y-%m-%d'),
                "timeline_end": (datetime.now() + timedelta(days=185)).strftime('%Y-%m-%d'),
                "notes": "Full day wedding photography and videography"
            }
        ]
        
        created_items = []
        
        for item_data in budget_items:
            # Find category ID
            category_id = None
            for cat_name, cat_id in self.categories.items():
                if cat_name.lower() == item_data["category"].lower():
                    category_id = cat_id
                    break
            
            if not category_id:
                print(f"⚠️ Category '{item_data['category']}' not found, using first available")
                category_id = list(self.categories.values())[0]
            
            data = {
                "project_id": self.project_id,
                "category_id": category_id,
                "item_name": item_data["item_name"],
                "vendor_name": item_data["vendor_name"],
                "estimated_budget": item_data["estimated_budget"],
                "realization": item_data["realization"],
                "status": item_data["status"],
                "timeline_start": item_data["timeline_start"],
                "timeline_end": item_data["timeline_end"],
                "notes": item_data["notes"]
            }
            
            try:
                response = requests.post(url, json=data, headers=headers)
                if response.status_code == 200:
                    result = response.json()
                    created_items.append(result)
                    print(f"✅ Created budget item: {item_data['item_name']} ({item_data['category']})")
                else:
                    print(f"❌ Failed to create {item_data['item_name']}: {response.status_code}")
            except Exception as e:
                print(f"❌ Error creating {item_data['item_name']}: {str(e)}")
        
        return created_items

    def create_installments(self, budget_items):
        """Create installments for budget items"""
        url = f"{self.base_url}/installments"
        headers = {'Authorization': f'Bearer {self.token}', 'Content-Type': 'application/json'}
        
        for item in budget_items:
            if item['realization'] > 0:
                # Create 2-3 installments per item
                installments = [
                    {
                        "amount": item['realization'] * 0.5,  # 50% DP
                        "due_date": (datetime.now() + timedelta(days=30)).strftime('%Y-%m-%d'),
                        "description": "Down Payment 50%"
                    },
                    {
                        "amount": item['realization'] * 0.3,  # 30% Term 2
                        "due_date": (datetime.now() + timedelta(days=90)).strftime('%Y-%m-%d'),
                        "description": "Second Payment 30%"
                    },
                    {
                        "amount": item['realization'] * 0.2,  # 20% Final
                        "due_date": (datetime.now() + timedelta(days=150)).strftime('%Y-%m-%d'),
                        "description": "Final Payment 20%"
                    }
                ]
                
                for inst_data in installments:
                    data = {
                        "budget_item_id": item['id'],
                        "amount": int(inst_data["amount"]),
                        "due_date": inst_data["due_date"],
                        "description": inst_data["description"]
                    }
                    
                    try:
                        response = requests.post(url, json=data, headers=headers)
                        if response.status_code == 200:
                            print(f"✅ Created installment for {item['item_name']}: {inst_data['description']}")
                        else:
                            print(f"❌ Failed to create installment for {item['item_name']}: {response.status_code}")
                    except Exception as e:
                        print(f"❌ Error creating installment: {str(e)}")

    def create_test_data(self):
        """Create all test data"""
        print("🎯 Creating test data for Budget Breakdown table view testing...")
        
        if not self.login():
            return False
        
        if not self.get_categories():
            return False
        
        if not self.create_project():
            return False
        
        budget_items = self.create_budget_items()
        if budget_items:
            self.create_installments(budget_items)
        
        print(f"\n✅ Test data creation completed!")
        print(f"Project ID: {self.project_id}")
        print(f"Budget Items: {len(budget_items)}")
        print("You can now test the Budget Breakdown table view features.")
        
        return True

def main():
    creator = TestDataCreator()
    success = creator.create_test_data()
    return 0 if success else 1

if __name__ == "__main__":
    sys.exit(main())