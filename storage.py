import sqlite3
import json
import uuid
from datetime import datetime
from werkzeug.security import generate_password_hash, check_password_hash
from config import Config

class Storage:
    """
    SQLite Storage interface for managing users, authentication, and user-scoped transcriptions.
    """
    def __init__(self, db_path=None):
        self.db_path = db_path or Config.DB_PATH
        self._init_db()

    def _get_connection(self):
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_db(self):
        """Initialize database schemas and handle migrations."""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            
            # Users Table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS users (
                    id TEXT PRIMARY KEY,
                    username TEXT UNIQUE NOT NULL,
                    email TEXT UNIQUE NOT NULL,
                    password_hash TEXT NOT NULL,
                    created_at TEXT NOT NULL
                )
            ''')
            
            # Transcriptions Table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS transcriptions (
                    id TEXT PRIMARY KEY,
                    user_id TEXT DEFAULT 'default_user',
                    filename TEXT NOT NULL,
                    audio_path TEXT NOT NULL,
                    title TEXT NOT NULL,
                    tag TEXT DEFAULT 'General',
                    transcript_text TEXT NOT NULL,
                    segments_json TEXT NOT NULL,
                    language TEXT DEFAULT 'en',
                    duration REAL DEFAULT 0.0,
                    word_count INTEGER DEFAULT 0,
                    char_count INTEGER DEFAULT 0,
                    created_at TEXT NOT NULL
                )
            ''')

            # Handle column migration for existing databases missing user_id
            cursor.execute("PRAGMA table_info(transcriptions)")
            columns = [col['name'] for col in cursor.fetchall()]
            if 'user_id' not in columns:
                cursor.execute("ALTER TABLE transcriptions ADD COLUMN user_id TEXT DEFAULT 'default_user'")

            conn.commit()

    # --- User Authentication Methods ---
    def create_user(self, username: str, email: str, password: str) -> dict:
        """Register a new user with hashed password."""
        username = username.strip()
        email = email.strip().lower()

        if not username or not email or not password:
            raise ValueError("Username, email, and password are required.")

        # Check existing username/email
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT id FROM users WHERE email = ? OR username = ?", (email, username))
            if cursor.fetchone():
                raise ValueError("User with this email or username already exists.")

            user_id = str(uuid.uuid4())
            password_hash = generate_password_hash(password)
            created_at = datetime.now().strftime('%Y-%m-%d %H:%M:%S')

            cursor.execute('''
                INSERT INTO users (id, username, email, password_hash, created_at)
                VALUES (?, ?, ?, ?, ?)
            ''', (user_id, username, email, password_hash, created_at))
            conn.commit()

        return self.get_user_by_id(user_id)

    def get_user_by_email(self, email: str) -> dict:
        """Fetch user record by email."""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM users WHERE email = ?", (email.strip().lower(),))
            row = cursor.fetchone()
            return dict(row) if row else None

    def get_user_by_id(self, user_id: str) -> dict:
        """Fetch user record by ID (excluding password hash in return)."""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT id, username, email, created_at FROM users WHERE id = ?", (user_id,))
            row = cursor.fetchone()
            return dict(row) if row else None

    def verify_user(self, identifier: str, password: str) -> dict:
        """Verify user credentials via email or username and return user dict if valid."""
        identifier = identifier.strip().lower()
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM users WHERE LOWER(email) = ? OR LOWER(username) = ?", (identifier, identifier))
            row = cursor.fetchone()
            if not row:
                return None
            user = dict(row)
            if check_password_hash(user['password_hash'], password):
                return {
                    "id": user["id"],
                    "username": user["username"],
                    "email": user["email"],
                    "created_at": user["created_at"]
                }
            return None

    # --- Transcriptions Methods (User-Scoped) ---
    def save_transcription(self, data: dict, user_id: str = 'default_user') -> dict:
        """Save a new transcription record associated with a user."""
        rec_id = str(uuid.uuid4())
        created_at = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        title = data.get('title') or f"Audio Transcription ({datetime.now().strftime('%b %d, %H:%M')})"
        tag = data.get('tag', 'General')
        
        segments = data.get('segments', [])
        segments_str = json.dumps(segments, ensure_ascii=False)

        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                INSERT INTO transcriptions (
                    id, user_id, filename, audio_path, title, tag, transcript_text, 
                    segments_json, language, duration, word_count, char_count, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                rec_id,
                user_id,
                data.get('filename', 'audio_recording.wav'),
                data.get('audio_path', ''),
                title,
                tag,
                data.get('text', ''),
                segments_str,
                data.get('language', 'en'),
                data.get('duration', 0.0),
                data.get('word_count', 0),
                data.get('char_count', 0),
                created_at
            ))
            conn.commit()

        return self.get_by_id(rec_id, user_id=user_id)

    def get_all(self, user_id: str = 'default_user', tag_filter=None, search=None) -> list:
        """Fetch all transcriptions belonging to a user, with optional filtering."""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            query = "SELECT * FROM transcriptions WHERE user_id = ?"
            params = [user_id]

            if tag_filter and tag_filter != 'All':
                query += " AND tag = ?"
                params.append(tag_filter)
            if search:
                query += " AND (title LIKE ? OR transcript_text LIKE ?)"
                params.extend([f"%{search}%", f"%{search}%"])

            query += " ORDER BY created_at DESC"
            cursor.execute(query, params)
            rows = cursor.fetchall()

            records = []
            for r in rows:
                rec = dict(r)
                try:
                    rec['segments'] = json.loads(rec['segments_json'])
                except Exception:
                    rec['segments'] = []
                records.append(rec)
            return records

    def get_by_id(self, rec_id: str, user_id: str = None) -> dict:
        """Retrieve a single transcription record by ID, checking ownership if user_id is provided."""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            if user_id:
                cursor.execute("SELECT * FROM transcriptions WHERE id = ? AND user_id = ?", (rec_id, user_id))
            else:
                cursor.execute("SELECT * FROM transcriptions WHERE id = ?", (rec_id,))
            row = cursor.fetchone()
            if not row:
                return None
            rec = dict(row)
            try:
                rec['segments'] = json.loads(rec['segments_json'])
            except Exception:
                rec['segments'] = []
            return rec

    def update(self, rec_id: str, user_id: str = None, title=None, tag=None, transcript_text=None) -> dict:
        """Update an existing record's title, tag, or text for a specific user."""
        rec = self.get_by_id(rec_id, user_id=user_id)
        if not rec:
            return None

        new_title = title if title is not None else rec['title']
        new_tag = tag if tag is not None else rec['tag']
        new_text = transcript_text if transcript_text is not None else rec['transcript_text']
        word_count = len(new_text.split())
        char_count = len(new_text)

        with self._get_connection() as conn:
            cursor = conn.cursor()
            if user_id:
                cursor.execute('''
                    UPDATE transcriptions
                    SET title = ?, tag = ?, transcript_text = ?, word_count = ?, char_count = ?
                    WHERE id = ? AND user_id = ?
                ''', (new_title, new_tag, new_text, word_count, char_count, rec_id, user_id))
            else:
                cursor.execute('''
                    UPDATE transcriptions
                    SET title = ?, tag = ?, transcript_text = ?, word_count = ?, char_count = ?
                    WHERE id = ?
                ''', (new_title, new_tag, new_text, word_count, char_count, rec_id))
            conn.commit()

        return self.get_by_id(rec_id, user_id=user_id)

    def delete(self, rec_id: str, user_id: str = None) -> bool:
        """Delete a record by ID for a specific user."""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            if user_id:
                cursor.execute("DELETE FROM transcriptions WHERE id = ? AND user_id = ?", (rec_id, user_id))
            else:
                cursor.execute("DELETE FROM transcriptions WHERE id = ?", (rec_id,))
            conn.commit()
            return cursor.rowcount > 0
