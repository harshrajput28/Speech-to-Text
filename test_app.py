import os
import unittest
import json
from config import Config
from stt_engine import STTEngine
from storage import Storage
from export_helper import ExportHelper
from app import app

class TestSTTApp(unittest.TestCase):
    def setUp(self):
        Config.init_app()
        self.app = app.test_client()
        self.app.testing = True
        self.db = Storage()

    def test_config_directories(self):
        """Verify required storage directories are created."""
        self.assertTrue(os.path.exists(Config.UPLOAD_FOLDER))
        self.assertTrue(os.path.exists(Config.EXPORTS_FOLDER))
        self.assertTrue(os.path.exists(Config.DATA_FOLDER))

    def test_user_signup_and_login(self):
        """Verify user signup, password hashing, login, and authentication."""
        username = "testuser_auth"
        email = "testuser_auth@example.com"
        password = "secretpassword123"

        # Register user
        user = self.db.create_user(username, email, password)
        self.assertIsNotNone(user)
        self.assertEqual(user['username'], username)
        self.assertEqual(user['email'], email)

        # Verify password check
        verified = self.db.verify_user(email, password)
        self.assertIsNotNone(verified)
        self.assertEqual(verified['username'], username)

        # Test login API via Flask test client
        login_resp = self.app.post('/api/login', json={
            'identifier': email,
            'password': password
        })
        self.assertEqual(login_resp.status_code, 200)
        data = json.loads(login_resp.data)
        self.assertTrue(data['success'])

    def test_user_data_isolation(self):
        """Verify that transcriptions are isolated per user account."""
        user1 = self.db.create_user("user1", "user1@example.com", "pass123456")
        user2 = self.db.create_user("user2", "user2@example.com", "pass123456")

        sample_data1 = {
            "filename": "audio1.wav",
            "title": "User 1 Recording",
            "text": "Secret notes for user 1.",
            "segments": []
        }
        sample_data2 = {
            "filename": "audio2.wav",
            "title": "User 2 Recording",
            "text": "Private notes for user 2.",
            "segments": []
        }

        rec1 = self.db.save_transcription(sample_data1, user_id=user1['id'])
        rec2 = self.db.save_transcription(sample_data2, user_id=user2['id'])

        # User 1 history should contain rec1, but NOT rec2
        u1_history = self.db.get_all(user_id=user1['id'])
        u1_ids = [r['id'] for r in u1_history]
        self.assertIn(rec1['id'], u1_ids)
        self.assertNotIn(rec2['id'], u1_ids)

        # User 2 history should contain rec2, but NOT rec1
        u2_history = self.db.get_all(user_id=user2['id'])
        u2_ids = [r['id'] for r in u2_history]
        self.assertIn(rec2['id'], u2_ids)
        self.assertNotIn(rec1['id'], u2_ids)

    def test_export_formats(self):
        """Verify export generator for TXT, JSON, and PDF."""
        sample_record = {
            "id": "test-uuid-1234",
            "filename": "sample.mp3",
            "title": "Sample Lecture",
            "tag": "Lecture",
            "transcript_text": "Welcome to Python Web Development.",
            "segments": [{"id": 0, "start": 0.0, "end": 3.0, "text": "Welcome to Python Web Development."}],
            "duration": 3.0,
            "word_count": 5,
            "char_count": 33,
            "language": "en",
            "created_at": "2026-07-31 12:00:00"
        }

        # TXT
        txt_output = ExportHelper.export_txt(sample_record)
        self.assertIn("Sample Lecture", txt_output)
        self.assertIn("Welcome to Python Web Development.", txt_output)

        # JSON
        json_output = ExportHelper.export_json(sample_record)
        parsed = json.loads(json_output)
        self.assertEqual(parsed['title'], "Sample Lecture")

        # PDF
        pdf_path = os.path.join(Config.EXPORTS_FOLDER, "test_sample.pdf")
        out_path = ExportHelper.export_pdf(sample_record, pdf_path)
        self.assertTrue(os.path.exists(out_path))

    def test_auth_protected_routes(self):
        """Verify that unauthenticated requests redirect to login."""
        # Unauthenticated GET / should redirect to /login
        response = self.app.get('/')
        self.assertEqual(response.status_code, 302)
        self.assertTrue(response.location.endswith('/login'))

        # Unauthenticated API request should return 401 Unauthorized
        api_resp = self.app.get('/api/history')
        self.assertEqual(api_resp.status_code, 401)

if __name__ == '__main__':
    unittest.main()
