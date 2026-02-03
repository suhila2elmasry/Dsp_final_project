import os
import librosa
import numpy as np

# --- SETTINGS ---
# Lower sample rate/higher hop makes it faster (needed since we now check 12 keys!)
SAMPLE_RATE = 11025
HOP_LENGTH = 1024


def extract_chroma(file_path):
    try:
        y, sr = librosa.load(file_path, sr=SAMPLE_RATE, mono=True)
        y, _ = librosa.effects.trim(y)

        if len(y) < sr:  # If less than 1 second
            return None, "Audio too short"

        # Separate harmonics to ignore drums
        y_harmonic, _ = librosa.effects.hpss(y)

        # CENS chroma is better for matching humming stats
        chroma = librosa.feature.chroma_cens(y=y_harmonic, sr=sr, hop_length=HOP_LENGTH)
        return chroma, None
    except Exception as e:
        return None, str(e)


def match_humming(hum_path, songs_folder):
    print(f"🔍 Analyzing: {hum_path} (Checking 12 musical keys...)")

    hum_chroma, error = extract_chroma(hum_path)
    if hum_chroma is None:
        return f"Error: {error}", "0%"

    best_match = None
    lowest_cost = float('inf')

    if not os.path.exists(songs_folder):
        return "Error: Songs folder missing", "0%"

    songs = [f for f in os.listdir(songs_folder) if f.endswith(('.mp3', '.wav'))]
    if not songs:
        return "No songs in DB", "0%"

    for song_file in songs:
        song_path = os.path.join(songs_folder, song_file)
        song_chroma, _ = extract_chroma(song_path)

        if song_chroma is not None:
            # --- KEY INVARIANCE TRICK ---
            # We check the humming against the song 12 times,
            # shifting the pitch by 1 semitone each time.

            song_best_cost = float('inf')

            # Check original pitch + 11 shifts
            for i in range(12):
                # Roll the chroma vector (Simulate humming higher/lower)
                shifted_hum = np.roll(hum_chroma, i, axis=0)

                try:
                    # Subsequence DTW matching
                    D, wp = librosa.sequence.dtw(shifted_hum, song_chroma, subseq=True)
                    cost = np.min(D[-1, :]) / wp.shape[0]

                    if cost < song_best_cost:
                        song_best_cost = cost
                except:
                    pass

            print(f"   vs {song_file}: Cost = {song_best_cost:.4f}")

            if song_best_cost < lowest_cost:
                lowest_cost = song_best_cost
                best_match = song_file

    # Threshold for "No Match" (Adjust if needed)
    if lowest_cost > 0.6:
        return "No close match found", "Low"

    if best_match:
        # Simple score conversion
        score = max(0, 100 - (lowest_cost * 100))
        return best_match, f"{score:.1f}%"

    return "No match found", "0%"