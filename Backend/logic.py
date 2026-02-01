import os
import librosa
import numpy as np

# Audio settings
SAMPLE_RATE = 22050
HOP_LENGTH = 512


def load_audio_features(path, is_reference=True):
    """
    Extracts Chroma features.
    is_reference=True: Applies Beat Tracking (better for songs).
    is_reference=False: No beat tracking (better for free-form humming).
    """
    try:
        y, sr = librosa.load(path, sr=SAMPLE_RATE, mono=True)

        # Separating harmonic component usually helps
        y_harm = librosa.effects.harmonic(y)

        # Extract Chroma (Pitch content)
        chroma = librosa.feature.chroma_cqt(y=y_harm, sr=sr, hop_length=HOP_LENGTH)

        # Normalize
        chroma = librosa.util.normalize(chroma, axis=0)

        # For reference songs, we sync to beats to reduce temporal variation
        if is_reference:
            tempo, beats = librosa.beat.beat_track(y=y, sr=sr, hop_length=HOP_LENGTH)
            if len(beats) > 1:
                chroma = librosa.util.sync(chroma, beats, aggregate=np.mean)

        return chroma
    except Exception as e:
        print(f"Error processing {path}: {e}")
        return None


def compute_dtw_distance(chroma_ref, chroma_query):
    """
    Computes DTW distance with Key Invariance (Circular Shift).
    """
    best_cost = np.inf

    # Try all 12 pitch shifts (to handle singing in different key)
    for shift in range(12):
        shifted_query = np.roll(chroma_query, shift, axis=0)

        # We must transpose to shape (N, 12) for librosa dtw
        D, wp = librosa.sequence.dtw(X=chroma_ref, Y=shifted_query, metric='cosine')

        # Normalize cost by path length
        cost = D[-1, -1] / len(wp)

        if cost < best_cost:
            best_cost = cost

    return best_cost


def match_hum(hum_path, song_database):
    """
    Compares the hum against the pre-loaded database.
    """
    query_features = load_audio_features(hum_path, is_reference=False)

    if query_features is None:
        return []

    results = []

    for song_name, song_features in song_database.items():
        score = compute_dtw_distance(song_features, query_features)
        # Convert score to a percentage-like match (lower score is better)
        results.append({
            "name": song_name,
            "score": float(score)  # Float for JSON serialization
        })

    # Sort by lowest score (best match first)
    results.sort(key=lambda x: x['score'])
    return results