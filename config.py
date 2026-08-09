import os

class Config:
    """Application configuration parameters."""
    BASE_DIR = os.path.abspath(os.path.dirname(__file__))
    SECRET_KEY = os.getenv('SECRET_KEY', 'speech_to_text_secret_key_2026_super_secure')
    
    # Storage Directories
    UPLOAD_FOLDER = os.path.join(BASE_DIR, 'uploads')
    EXPORTS_FOLDER = os.path.join(BASE_DIR, 'exports')
    DATA_FOLDER = os.path.join(BASE_DIR, 'data')
    DB_PATH = os.path.join(DATA_FOLDER, 'stt_database.db')

    # Upload Constraints
    ALLOWED_EXTENSIONS = {'wav', 'mp3', 'm4a', 'flac', 'ogg', 'webm'}
    MAX_CONTENT_LENGTH = 100 * 1024 * 1024  # 100 MB max upload limit

    # STT Engine Settings
    # Models available: 'tiny', 'base', 'small', 'medium', 'large-v3'
    DEFAULT_WHISPER_MODEL = os.getenv('WHISPER_MODEL', 'base')
    WHISPER_DEVICE = os.getenv('WHISPER_DEVICE', 'cpu')
    WHISPER_COMPUTE_TYPE = os.getenv('WHISPER_COMPUTE_TYPE', 'int8')

    # OpenAI API Configuration (Optional Fallback)
    OPENAI_API_KEY = os.getenv('OPENAI_API_KEY', None)

    @classmethod
    def init_app(cls):
        """Ensure all required runtime directories exist."""
        for folder in [cls.UPLOAD_FOLDER, cls.EXPORTS_FOLDER, cls.DATA_FOLDER]:
            os.makedirs(folder, exist_ok=True)
