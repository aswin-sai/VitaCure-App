#!/usr/bin/env python3
"""
VitaCure Backend API Testing Suite
Tests all backend endpoints comprehensively
"""

import requests
import json
import base64
from datetime import datetime
import uuid

# Configuration
BASE_URL = "https://medhelp-connect-1.preview.emergentagent.com/api"
TEST_USER_EMAIL = "sarah.johnson@example.com"
TEST_USER_PASSWORD = "SecurePass123!"
TEST_USER_NAME = "Sarah Johnson"
TEST_USER_PHONE = "+91-9876543210"

class VitaCureAPITester:
    def __init__(self):
        self.base_url = BASE_URL
        self.auth_token = None
        self.user_id = None
        self.test_booking_id = None
        self.results = {
            "passed": 0,
            "failed": 0,
            "errors": []
        }
    
    def log_result(self, test_name, success, message="", response_data=None):
        """Log test results"""
        status = "✅ PASS" if success else "❌ FAIL"
        print(f"{status}: {test_name}")
        if message:
            print(f"   {message}")
        if response_data and not success:
            print(f"   Response: {response_data}")
        
        if success:
            self.results["passed"] += 1
        else:
            self.results["failed"] += 1
            self.results["errors"].append(f"{test_name}: {message}")
        print()
    
    def test_user_registration(self):
        """Test user registration endpoint"""
        print("🔐 Testing User Registration...")
        
        # Test successful registration
        registration_data = {
            "email": TEST_USER_EMAIL,
            "password": TEST_USER_PASSWORD,
            "full_name": TEST_USER_NAME,
            "phone": TEST_USER_PHONE
        }
        
        try:
            response = requests.post(f"{self.base_url}/auth/register", json=registration_data)
            
            if response.status_code == 200:
                data = response.json()
                if "user" in data and "token" in data:
                    self.auth_token = data["token"]
                    self.user_id = data["user"]["id"]
                    self.log_result("User Registration", True, f"User registered successfully with ID: {self.user_id}")
                else:
                    self.log_result("User Registration", False, "Missing user or token in response", data)
            elif response.status_code == 400 and "already registered" in response.text:
                # User already exists, try to login instead
                self.log_result("User Registration", True, "User already exists (expected for repeated tests)")
                return self.test_user_login()
            else:
                self.log_result("User Registration", False, f"Status: {response.status_code}", response.text)
        except Exception as e:
            self.log_result("User Registration", False, f"Exception: {str(e)}")
        
        # Test duplicate email registration
        try:
            response = requests.post(f"{self.base_url}/auth/register", json=registration_data)
            if response.status_code == 400:
                self.log_result("Duplicate Email Registration", True, "Correctly rejected duplicate email")
            else:
                self.log_result("Duplicate Email Registration", False, f"Should have failed with 400, got {response.status_code}")
        except Exception as e:
            self.log_result("Duplicate Email Registration", False, f"Exception: {str(e)}")
    
    def test_user_login(self):
        """Test user login endpoint"""
        print("🔑 Testing User Login...")
        
        # Test successful login
        login_data = {
            "email": TEST_USER_EMAIL,
            "password": TEST_USER_PASSWORD
        }
        
        try:
            response = requests.post(f"{self.base_url}/auth/login", json=login_data)
            
            if response.status_code == 200:
                data = response.json()
                if "user" in data and "token" in data:
                    self.auth_token = data["token"]
                    self.user_id = data["user"]["id"]
                    self.log_result("User Login", True, f"Login successful for user: {data['user']['email']}")
                else:
                    self.log_result("User Login", False, "Missing user or token in response", data)
            else:
                self.log_result("User Login", False, f"Status: {response.status_code}", response.text)
        except Exception as e:
            self.log_result("User Login", False, f"Exception: {str(e)}")
        
        # Test invalid credentials
        invalid_login = {
            "email": TEST_USER_EMAIL,
            "password": "wrongpassword"
        }
        
        try:
            response = requests.post(f"{self.base_url}/auth/login", json=invalid_login)
            if response.status_code == 401:
                self.log_result("Invalid Login Credentials", True, "Correctly rejected invalid credentials")
            else:
                self.log_result("Invalid Login Credentials", False, f"Should have failed with 401, got {response.status_code}")
        except Exception as e:
            self.log_result("Invalid Login Credentials", False, f"Exception: {str(e)}")
    
    def test_token_validation(self):
        """Test token validation with /auth/me endpoint"""
        print("🎫 Testing Token Validation...")
        
        if not self.auth_token:
            self.log_result("Token Validation", False, "No auth token available")
            return
        
        headers = {"Authorization": f"Bearer {self.auth_token}"}
        
        try:
            response = requests.get(f"{self.base_url}/auth/me", headers=headers)
            
            if response.status_code == 200:
                data = response.json()
                if "email" in data and data["email"] == TEST_USER_EMAIL:
                    self.log_result("Token Validation", True, f"Token valid for user: {data['email']}")
                else:
                    self.log_result("Token Validation", False, "Invalid user data returned", data)
            else:
                self.log_result("Token Validation", False, f"Status: {response.status_code}", response.text)
        except Exception as e:
            self.log_result("Token Validation", False, f"Exception: {str(e)}")
        
        # Test invalid token
        invalid_headers = {"Authorization": "Bearer invalid_token"}
        try:
            response = requests.get(f"{self.base_url}/auth/me", headers=invalid_headers)
            if response.status_code == 401:
                self.log_result("Invalid Token Rejection", True, "Correctly rejected invalid token")
            else:
                self.log_result("Invalid Token Rejection", False, f"Should have failed with 401, got {response.status_code}")
        except Exception as e:
            self.log_result("Invalid Token Rejection", False, f"Exception: {str(e)}")
    
    def test_services_api(self):
        """Test services API endpoint"""
        print("🏥 Testing Services API...")
        
        try:
            response = requests.get(f"{self.base_url}/services")
            
            if response.status_code == 200:
                data = response.json()
                if isinstance(data, list) and len(data) >= 3:
                    # Check if default services exist
                    service_names = [service.get("name", "") for service in data]
                    expected_services = ["Basic Caretaking", "Post-Operative Care", "Physiotherapy"]
                    
                    all_found = all(any(expected in name for name in service_names) for expected in expected_services)
                    
                    if all_found:
                        # Verify service structure
                        first_service = data[0]
                        required_fields = ["name", "description", "icon", "price_range"]
                        has_all_fields = all(field in first_service for field in required_fields)
                        
                        if has_all_fields:
                            self.log_result("Services API", True, f"Found {len(data)} services with correct structure")
                        else:
                            missing_fields = [field for field in required_fields if field not in first_service]
                            self.log_result("Services API", False, f"Missing fields: {missing_fields}")
                    else:
                        self.log_result("Services API", False, f"Expected default services not found. Got: {service_names}")
                else:
                    self.log_result("Services API", False, f"Expected list with 3+ services, got: {len(data) if isinstance(data, list) else 'not a list'}")
            else:
                self.log_result("Services API", False, f"Status: {response.status_code}", response.text)
        except Exception as e:
            self.log_result("Services API", False, f"Exception: {str(e)}")
    
    def test_caregivers_api(self):
        """Test caregivers API endpoint"""
        print("👩‍⚕️ Testing Caregivers API...")
        
        try:
            response = requests.get(f"{self.base_url}/caregivers")
            
            if response.status_code == 200:
                data = response.json()
                if isinstance(data, list) and len(data) >= 2:
                    # Verify caregiver structure
                    first_caregiver = data[0]
                    required_fields = ["name", "qualification", "specializations", "rating", "hourly_rate"]
                    has_all_fields = all(field in first_caregiver for field in required_fields)
                    
                    if has_all_fields:
                        # Check data types
                        valid_types = (
                            isinstance(first_caregiver["rating"], (int, float)) and
                            isinstance(first_caregiver["hourly_rate"], (int, float)) and
                            isinstance(first_caregiver["specializations"], list)
                        )
                        
                        if valid_types:
                            self.log_result("Caregivers API", True, f"Found {len(data)} caregivers with correct structure")
                        else:
                            self.log_result("Caregivers API", False, "Invalid data types in caregiver fields")
                    else:
                        missing_fields = [field for field in required_fields if field not in first_caregiver]
                        self.log_result("Caregivers API", False, f"Missing fields: {missing_fields}")
                else:
                    self.log_result("Caregivers API", False, f"Expected list with 2+ caregivers, got: {len(data) if isinstance(data, list) else 'not a list'}")
            else:
                self.log_result("Caregivers API", False, f"Status: {response.status_code}", response.text)
        except Exception as e:
            self.log_result("Caregivers API", False, f"Exception: {str(e)}")
    
    def test_hospitals_api(self):
        """Test hospitals API endpoint"""
        print("🏥 Testing Hospitals API...")
        
        try:
            response = requests.get(f"{self.base_url}/hospitals")
            
            if response.status_code == 200:
                data = response.json()
                if isinstance(data, list) and len(data) >= 2:
                    # Verify hospital structure
                    first_hospital = data[0]
                    required_fields = ["name", "specialties", "description", "phone", "address", "rating"]
                    has_all_fields = all(field in first_hospital for field in required_fields)
                    
                    if has_all_fields:
                        # Check data types
                        valid_types = (
                            isinstance(first_hospital["rating"], (int, float)) and
                            isinstance(first_hospital["specialties"], list)
                        )
                        
                        if valid_types:
                            self.log_result("Hospitals API", True, f"Found {len(data)} hospitals with correct structure")
                        else:
                            self.log_result("Hospitals API", False, "Invalid data types in hospital fields")
                    else:
                        missing_fields = [field for field in required_fields if field not in first_hospital]
                        self.log_result("Hospitals API", False, f"Missing fields: {missing_fields}")
                else:
                    self.log_result("Hospitals API", False, f"Expected list with 2+ hospitals, got: {len(data) if isinstance(data, list) else 'not a list'}")
            else:
                self.log_result("Hospitals API", False, f"Status: {response.status_code}", response.text)
        except Exception as e:
            self.log_result("Hospitals API", False, f"Exception: {str(e)}")
    
    def test_booking_creation(self):
        """Test booking creation endpoint"""
        print("📅 Testing Booking Creation...")
        
        if not self.auth_token:
            self.log_result("Booking Creation", False, "No auth token available")
            return
        
        headers = {"Authorization": f"Bearer {self.auth_token}"}
        
        # Create sample base64 prescription image
        sample_prescription = base64.b64encode(b"sample prescription image data").decode('utf-8')
        
        booking_data = {
            "service_category": "Basic Caretaking",
            "patient_name": "John Doe",
            "patient_age": 65,
            "patient_gender": "Male",
            "condition": "Post-surgery recovery care needed",
            "service_date": "2024-01-15",
            "service_time": "10:00",
            "duration_hours": 4,
            "sessions": 1,
            "address": "123 Health Street, Mumbai, Maharashtra 400001",
            "prescriptions": [sample_prescription],
            "special_requirements": "Patient needs assistance with mobility",
            "emergency_contact": "+91-9876543210",
            "total_price": 2400.0
        }
        
        try:
            response = requests.post(f"{self.base_url}/bookings", json=booking_data, headers=headers)
            
            if response.status_code == 200:
                data = response.json()
                required_fields = ["id", "reference_number", "status", "payment_status", "created_at"]
                has_all_fields = all(field in data for field in required_fields)
                
                if has_all_fields:
                    self.test_booking_id = data["id"]
                    # Verify booking data
                    if (data["status"] == "pending" and 
                        data["payment_status"] == "pending" and
                        data["reference_number"].startswith("VC")):
                        self.log_result("Booking Creation", True, f"Booking created with reference: {data['reference_number']}")
                    else:
                        self.log_result("Booking Creation", False, f"Invalid booking status or reference format")
                else:
                    missing_fields = [field for field in required_fields if field not in data]
                    self.log_result("Booking Creation", False, f"Missing fields: {missing_fields}")
            else:
                self.log_result("Booking Creation", False, f"Status: {response.status_code}", response.text)
        except Exception as e:
            self.log_result("Booking Creation", False, f"Exception: {str(e)}")
    
    def test_booking_retrieval(self):
        """Test booking retrieval endpoints"""
        print("📋 Testing Booking Retrieval...")
        
        if not self.auth_token:
            self.log_result("Booking Retrieval", False, "No auth token available")
            return
        
        headers = {"Authorization": f"Bearer {self.auth_token}"}
        
        # Test get all bookings
        try:
            response = requests.get(f"{self.base_url}/bookings", headers=headers)
            
            if response.status_code == 200:
                data = response.json()
                if isinstance(data, list):
                    if len(data) > 0:
                        self.log_result("Get All Bookings", True, f"Retrieved {len(data)} bookings")
                        
                        # Test get specific booking
                        if self.test_booking_id:
                            self.test_specific_booking_retrieval(headers)
                    else:
                        self.log_result("Get All Bookings", True, "No bookings found (expected for new user)")
                else:
                    self.log_result("Get All Bookings", False, "Response is not a list")
            else:
                self.log_result("Get All Bookings", False, f"Status: {response.status_code}", response.text)
        except Exception as e:
            self.log_result("Get All Bookings", False, f"Exception: {str(e)}")
    
    def test_specific_booking_retrieval(self, headers):
        """Test specific booking retrieval"""
        if not self.test_booking_id:
            self.log_result("Get Specific Booking", False, "No booking ID available")
            return
        
        try:
            response = requests.get(f"{self.base_url}/bookings/{self.test_booking_id}", headers=headers)
            
            if response.status_code == 200:
                data = response.json()
                if data.get("id") == self.test_booking_id:
                    self.log_result("Get Specific Booking", True, f"Retrieved booking: {data.get('reference_number')}")
                else:
                    self.log_result("Get Specific Booking", False, "Booking ID mismatch")
            else:
                self.log_result("Get Specific Booking", False, f"Status: {response.status_code}", response.text)
        except Exception as e:
            self.log_result("Get Specific Booking", False, f"Exception: {str(e)}")
    
    def test_payment_processing(self):
        """Test payment processing endpoint"""
        print("💳 Testing Payment Processing...")
        
        if not self.auth_token or not self.test_booking_id:
            self.log_result("Payment Processing", False, "No auth token or booking ID available")
            return
        
        headers = {"Authorization": f"Bearer {self.auth_token}"}
        
        try:
            response = requests.post(f"{self.base_url}/bookings/{self.test_booking_id}/payment", headers=headers)
            
            if response.status_code == 200:
                data = response.json()
                if data.get("success") == True:
                    self.log_result("Payment Processing", True, "Payment processed successfully")
                    
                    # Verify booking status updated
                    self.verify_booking_status_after_payment(headers)
                else:
                    self.log_result("Payment Processing", False, "Payment not successful")
            else:
                self.log_result("Payment Processing", False, f"Status: {response.status_code}", response.text)
        except Exception as e:
            self.log_result("Payment Processing", False, f"Exception: {str(e)}")
    
    def verify_booking_status_after_payment(self, headers):
        """Verify booking status is updated after payment"""
        try:
            response = requests.get(f"{self.base_url}/bookings/{self.test_booking_id}", headers=headers)
            
            if response.status_code == 200:
                data = response.json()
                if data.get("payment_status") == "paid" and data.get("status") == "confirmed":
                    self.log_result("Booking Status Update", True, "Booking status correctly updated after payment")
                else:
                    self.log_result("Booking Status Update", False, f"Status not updated: payment_status={data.get('payment_status')}, status={data.get('status')}")
            else:
                self.log_result("Booking Status Update", False, f"Failed to retrieve booking after payment")
        except Exception as e:
            self.log_result("Booking Status Update", False, f"Exception: {str(e)}")
    
    def test_unauthorized_access(self):
        """Test unauthorized access to protected endpoints"""
        print("🚫 Testing Unauthorized Access...")
        
        protected_endpoints = [
            ("/auth/me", "GET"),
            ("/bookings", "GET"),
            ("/bookings", "POST")
        ]
        
        for endpoint, method in protected_endpoints:
            try:
                if method == "GET":
                    response = requests.get(f"{self.base_url}{endpoint}")
                else:
                    response = requests.post(f"{self.base_url}{endpoint}", json={})
                
                if response.status_code == 401:
                    self.log_result(f"Unauthorized {method} {endpoint}", True, "Correctly rejected unauthorized request")
                else:
                    self.log_result(f"Unauthorized {method} {endpoint}", False, f"Should have failed with 401, got {response.status_code}")
            except Exception as e:
                self.log_result(f"Unauthorized {method} {endpoint}", False, f"Exception: {str(e)}")
    
    def run_all_tests(self):
        """Run all tests in sequence"""
        print("🚀 Starting VitaCure Backend API Tests")
        print("=" * 50)
        
        # Authentication flow
        self.test_user_registration()
        self.test_user_login()
        self.test_token_validation()
        
        # Public APIs
        self.test_services_api()
        self.test_caregivers_api()
        self.test_hospitals_api()
        
        # Booking flow (requires authentication)
        self.test_booking_creation()
        self.test_booking_retrieval()
        self.test_payment_processing()
        
        # Security tests
        self.test_unauthorized_access()
        
        # Summary
        print("=" * 50)
        print("🏁 Test Summary")
        print(f"✅ Passed: {self.results['passed']}")
        print(f"❌ Failed: {self.results['failed']}")
        
        if self.results['errors']:
            print("\n🔍 Failed Tests:")
            for error in self.results['errors']:
                print(f"   • {error}")
        
        return self.results['failed'] == 0

if __name__ == "__main__":
    tester = VitaCureAPITester()
    success = tester.run_all_tests()
    
    if success:
        print("\n🎉 All tests passed!")
    else:
        print(f"\n⚠️  {tester.results['failed']} tests failed!")