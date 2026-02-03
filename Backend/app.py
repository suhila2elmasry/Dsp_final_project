import os
from flask import Flask, render_template, request, jsonify, send_from_directory
from werkzeug.utils import secure_filename

# --- CONFIGURATION ---
BACKEND_DIR = os.path.dirname(os.path.abspath(__file__))
TEMPLATE_DIR = os.path.join(BACKEND_DIR, '../Frontend/templates')
STATIC_DIR = os.path.join(BACKEND_DIR, '../Frontend/static')
UPLOAD_FOLDER = os.path.join(BACKEND_DIR, 'uploads')
SONGS_FOLDER = os.path.join(BACKEND_DIR, '../songs')

app = Flask(__name__, template_folder=TEMPLATE_DIR, static_folder=STATIC_DIR)
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER

os.makedirs(UPLOAD_FOLDER, exist_ok=True)

# --- LOGIC INTEGRATION ---
try:
    import logic

    print("✅ Found logic.py")
except ImportError:
    logic = None
    print("⚠️ logic.py not found. Using dummy matcher.")


def process_match(filepath):
    if logic:
        try:
            return logic.match_humming(filepath, SONGS_FOLDER)
        except AttributeError:
            return "Error: Function 'match_humming' not found", "0%"
    return "Test Song (Logic Not Connected)", "0%"


# --- ROUTES ---

@app.route('/')
def index():
    return render_template('index.html')


# 🆕 Route to play the user's humming
@app.route('/uploads/<filename>')
def stream_upload(filename):
    return send_from_directory(app.config['UPLOAD_FOLDER'], filename)


# 🆕 Route to play the matched song from the database
@app.route('/songs/<filename>')
def stream_song(filename):
    return send_from_directory(SONGS_FOLDER, filename)


@app.route('/upload', methods=['POST'])
def upload_audio():
    if 'audio_data' not in request.files:
        return jsonify({'error': 'No file part'}), 400

    file = request.files['audio_data']
    if file.filename == '':
        return jsonify({'error': 'No selected file'}), 400

    if file:
        filename = secure_filename(file.filename) or "recording.wav"
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        file.save(filepath)

        song_name, confidence = process_match(filepath)

        # 🆕 Return URLs so the frontend can play the audio
        return jsonify({
            'song_name': song_name,
            'confidence': confidence,
            'hum_url': f"/uploads/{filename}",
            'song_url': f"/songs/{song_name}"
        })


if __name__ == '__main__':
    app.run(debug=True)