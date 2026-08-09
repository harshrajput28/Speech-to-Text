import os
import uuid
import logging
from functools import wraps
from flask import Flask, render_template, request, jsonify, send_from_directory, Response, send_file, session, redirect, url_for
from flask_cors import CORS
from werkzeug.utils import secure_filename

from config import Config
from stt_engine import STTEngine
from storage import Storage
from export_helper import ExportHelper

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# Initialize Config & Directories
Config.init_app()

app = Flask(__name__, template_folder='templates', static_folder='static')
app.config.from_object(Config)
app.secret_key = Config.SECRET_KEY
CORS(app)

# Initialize Engine & Database
stt_engine = STTEngine()
db = Storage()

def login_required(f):
    """Decorator to enforce authentication on protected dashboard views and API endpoints."""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            if request.path.startswith('/api/'):
                return jsonify({'error': 'Unauthorized', 'redirect': '/login'}), 401
            return redirect(url_for('login_page'))
        return f(*args, **kwargs)
    return decorated_function

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in Config.ALLOWED_EXTENSIONS

# --- Authentication Routes ---
@app.route('/login', methods=['GET'])
def login_page():
    if 'user_id' in session:
        return redirect(url_for('index'))
    return render_template('login.html')

@app.route('/signup', methods=['GET'])
def signup_page():
    if 'user_id' in session:
        return redirect(url_for('index'))
    return render_template('signup.html')

@app.route('/api/login', methods=['POST'])
def login_api():
    data = request.get_json() or {}
    identifier = data.get('identifier', '').strip()
    password = data.get('password', '')

    if not identifier or not password:
        return jsonify({'error': 'Email/Username and Password are required.'}), 400

    user = db.verify_user(identifier, password)
    if not user:
        return jsonify({'error': 'Invalid email/username or password.'}), 401

    session['user_id'] = user['id']
    session['username'] = user['username']
    session['email'] = user['email']

    return jsonify({'success': True, 'message': 'Logged in successfully', 'user': user})

@app.route('/api/signup', methods=['POST'])
def signup_api():
    data = request.get_json() or {}
    username = data.get('username', '').strip()
    email = data.get('email', '').strip()
    password = data.get('password', '')

    if not username or not email or not password:
        return jsonify({'error': 'Username, email, and password are required.'}), 400

    try:
        user = db.create_user(username, email, password)
        session['user_id'] = user['id']
        session['username'] = user['username']
        session['email'] = user['email']
        return jsonify({'success': True, 'message': 'Registration successful', 'user': user})
    except ValueError as val_err:
        return jsonify({'error': str(val_err)}), 400
    except Exception as e:
        logger.error(f"Signup error: {e}", exc_info=True)
        return jsonify({'error': 'An unexpected error occurred during signup.'}), 500

@app.route('/logout', methods=['GET', 'POST'])
def logout():
    session.clear()
    return redirect(url_for('login_page'))

@app.route('/api/me', methods=['GET'])
@login_required
def get_current_user():
    return jsonify({
        'success': True,
        'user': {
            'id': session.get('user_id'),
            'username': session.get('username'),
            'email': session.get('email')
        }
    })

# --- Application Dashboard Routes ---
@app.route('/')
@login_required
def index():
    """Render main Speech-to-Text web dashboard."""
    return render_template('index.html', username=session.get('username', 'User'))

@app.route('/uploads/<path:filename>')
@login_required
def serve_upload(filename):
    """Serve uploaded audio files for interactive audio playback."""
    return send_from_directory(Config.UPLOAD_FOLDER, filename)

@app.route('/api/transcribe', methods=['POST'])
@login_required
def transcribe_audio():
    """
    Endpoint for uploading audio file or microphone recording chunk.
    Transcribes audio using Whisper engine and stores result in database.
    """
    if 'audio' not in request.files:
        return jsonify({'error': 'No audio file provided'}), 400

    file = request.files['audio']
    if file.filename == '':
        return jsonify({'error': 'Empty filename'}), 400

    tag = request.form.get('tag', 'General')
    title = request.form.get('title', '')
    language = request.form.get('language', 'auto')
    task = request.form.get('task', 'transcribe')

    filename = secure_filename(file.filename)
    if not filename:
        ext = 'wav'
        filename = f"recording_{uuid.uuid4().hex[:8]}.{ext}"
    else:
        ext = filename.rsplit('.', 1)[1].lower() if '.' in filename else 'wav'
        filename = f"{uuid.uuid4().hex[:8]}_{filename}"

    save_path = os.path.join(Config.UPLOAD_FOLDER, filename)
    file.save(save_path)

    try:
        logger.info(f"Processing audio file: {save_path} | language: {language} | task: {task} | user: {session.get('username')}")
        result = stt_engine.transcribe_audio(save_path, language=language, task=task)
        
        # Prepare storage payload
        payload = {
            "filename": filename,
            "audio_path": f"/uploads/{filename}",
            "title": title or f"Audio Transcription ({filename.rsplit('_', 1)[-1]})",
            "tag": tag,
            "text": result['text'],
            "segments": result['segments'],
            "language": result['language'],
            "duration": result['duration'],
            "word_count": result['word_count'],
            "char_count": result['char_count']
        }

        user_id = session.get('user_id', 'default_user')
        record = db.save_transcription(payload, user_id=user_id)
        return jsonify({
            'success': True,
            'message': 'Transcription completed successfully',
            'data': record
        }), 200

    except Exception as e:
        logger.error(f"Failed to transcribe audio: {e}", exc_info=True)
        return jsonify({'error': f'Transcription failed: {str(e)}'}), 500

@app.route('/api/history', methods=['GET'])
@login_required
def get_history():
    """Retrieve history records for logged in user."""
    tag = request.args.get('tag', None)
    search = request.args.get('search', None)
    user_id = session.get('user_id', 'default_user')
    records = db.get_all(user_id=user_id, tag_filter=tag, search=search)
    return jsonify({'success': True, 'count': len(records), 'data': records})

@app.route('/api/history/<rec_id>', methods=['GET', 'PUT', 'DELETE'])
@login_required
def handle_record(rec_id):
    """Get, update, or delete a specific transcription record."""
    user_id = session.get('user_id', 'default_user')
    
    if request.method == 'GET':
        record = db.get_by_id(rec_id, user_id=user_id)
        if not record:
            return jsonify({'error': 'Record not found'}), 404
        return jsonify({'success': True, 'data': record})

    elif request.method == 'PUT':
        data = request.get_json() or {}
        updated = db.update(
            rec_id,
            user_id=user_id,
            title=data.get('title'),
            tag=data.get('tag'),
            transcript_text=data.get('transcript_text')
        )
        if not updated:
            return jsonify({'error': 'Record not found'}), 404
        return jsonify({'success': True, 'data': updated})

    elif request.method == 'DELETE':
        success = db.delete(rec_id, user_id=user_id)
        if not success:
            return jsonify({'error': 'Record not found'}), 404
        return jsonify({'success': True, 'message': 'Record deleted successfully'})

@app.route('/api/export/<rec_id>/<fmt>', methods=['GET'])
@login_required
def export_record(rec_id, fmt):
    """Export transcription in TXT, JSON, or PDF format."""
    user_id = session.get('user_id', 'default_user')
    record = db.get_by_id(rec_id, user_id=user_id)
    if not record:
        return jsonify({'error': 'Record not found'}), 404

    fmt = fmt.lower()
    safe_title = "".join(c if c.isalnum() or c in (' ', '_', '-') else '_' for c in record['title']).strip()
    filename_base = f"{safe_title}_{record['id'][:6]}"

    if fmt == 'txt':
        content = ExportHelper.export_txt(record)
        return Response(
            content,
            mimetype='text/plain',
            headers={'Content-Disposition': f'attachment;filename={filename_base}.txt'}
        )
    elif fmt == 'json':
        content = ExportHelper.export_json(record)
        return Response(
            content,
            mimetype='application/json',
            headers={'Content-Disposition': f'attachment;filename={filename_base}.json'}
        )
    elif fmt == 'pdf':
        pdf_path = os.path.join(Config.EXPORTS_FOLDER, f"{filename_base}.pdf")
        ExportHelper.export_pdf(record, pdf_path)
        return send_file(
            pdf_path,
            as_attachment=True,
            download_name=f"{filename_base}.pdf",
            mimetype='application/pdf'
        )
    else:
        return jsonify({'error': f'Unsupported export format: {fmt}'}), 400

if __name__ == '__main__':
    print("Starting Speech-to-Text Dashboard Server...")
    print("Open your browser and navigate to: http://127.0.0.1:5000")
    app.run(host='0.0.0.0', port=5000, debug=True)
