import os
import time
from flask import Flask, render_template, request, jsonify, send_from_directory
from logic import load_audio_features, match_hum

# Get the absolute path of the folder where app.py is located
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# Calculate paths relative to Backend/ folder
# We go ".." (up one level) to get to Frontend and songs
TEMPLATE_DIR = os.path.join(BASE_DIR, '../Frontend/templates')
STATIC_DIR = os.path.join(BASE_DIR, '../Frontend/static')
SONGS_FOLDER = os.path.join(BASE_DIR, '../songs')
UPLOADS_FOLDER = os.path.join(BASE_DIR, '../uploads')

# Create folders if they don't exist
os.makedirs(UPLOADS_FOLDER, exist_ok=True)
os.makedirs(SONGS_FOLDER, exist_ok=True)

# Initialize Flask with custom paths
app = Flask(__name__, template_folder=TEMPLATE_DIR, static_folder=STATIC_DIR)

# Global Database Variable
song_database = {}


def init_db():
    print("--- Loading Song Database ---")
    if not os.path.exists(SONGS_FOLDER):
        print(f"ERROR: Songs folder not found at {SONGS_FOLDER}")
        return

    files = [f for f in os.listdir(SONGS_FOLDER) if f.endswith(('.mp3', '.wav'))]

    for f in files:
        path = os.path.join(SONGS_FOLDER, f)
        print(f"Processing: {f}...")
        features = load_audio_features(path, is_reference=True)
        if features is not None:
            song_database[f] = features
    print(f"--- Database Loaded: {len(song_database)} songs ready ---")


@app.route('/')
def index():
    return render_template('index.html')


@app.route('/songs/<filename>')
def stream_song(filename):
    return send_from_directory(SONGS_FOLDER, filename)


@app.route('/uploads/<filename>')
def stream_upload(filename):
    return send_from_directory(UPLOADS_FOLDER, filename)


@app.route('/identify', methods=['POST'])
def identify():
    if 'file' not in request.files:
        return jsonify({"error": "No file uploaded"}), 400

    file = request.files['file']
    if file.filename == '':
        return jsonify({"error": "No selected file"}), 400

    filename = f"hum_{int(time.time())}.wav"
    filepath = os.path.join(UPLOADS_FOLDER, filename)
    file.save(filepath)

    try:
        matches = match_hum(filepath, song_database)
        return jsonify({
            "success": True,
            "matches": matches[:5],
            "hum_filename": filename
        })
    except Exception as e:
        return jsonify({"success": False, "error": str(e)})


if __name__ == '__main__':
    init_db()
    app.run(debug=True, port=5000)
