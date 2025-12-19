import unittest
import json
import sys
import os

# Add parent directory to path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from app import create_app
from models import db, User

class APITestCase(unittest.TestCase):
    def setUp(self):
        """Set up test environment"""
        self.app = create_app()
        self.app.config['TESTING'] = True
        self.app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///:memory:'
        self.client = self.app.test_client()
        
        with self.app.app_context():
            db.create_all()
    
    def tearDown(self):
        """Clean up after tests"""
        with self.app.app_context():
            db.session.remove()
            db.drop_all()
    
    def test_health_check(self):
        """Test health check endpoint"""
        response = self.client.get('/api/health')
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.data)
        self.assertEqual(data['status'], 'healthy')
    
    def test_signup(self):
        """Test user signup"""
        response = self.client.post('/api/auth/signup', 
            json={
                'email': 'test@example.com',
                'password': 'password123',
                'name': 'Test User'
            })
        self.assertEqual(response.status_code, 201)
        data = json.loads(response.data)
        self.assertIn('user', data)
        self.assertEqual(data['user']['email'], 'test@example.com')
    
    def test_login(self):
        """Test user login"""
        # First create a user
        self.client.post('/api/auth/signup',
            json={
                'email': 'test@example.com',
                'password': 'password123'
            })
        
        # Now try to login
        response = self.client.post('/api/auth/login',
            json={
                'email': 'test@example.com',
                'password': 'password123'
            })
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.data)
        self.assertEqual(data['message'], 'Login successful')
    
    def test_login_invalid_credentials(self):
        """Test login with invalid credentials"""
        response = self.client.post('/api/auth/login',
            json={
                'email': 'nonexistent@example.com',
                'password': 'wrongpassword'
            })
        self.assertEqual(response.status_code, 401)

if __name__ == '__main__':
    unittest.main()