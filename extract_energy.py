import argparse
import json
import sys

import librosa
import numpy as np

DEFAULT_HOP_LENGTH = 512
DEFAULT_FRAME_LENGTH = 2048
DEFAULT_SMOOTHING_ALPHA = 0.2


def exponential_smooth(values, alpha):
    if not values:
        return []
    alpha = min(max(alpha, 0.0), 1.0)
    smoothed = [values[0]]
    for value in values[1:]:
        smoothed.append((alpha * value) + ((1.0 - alpha) * smoothed[-1]))
    return smoothed

def extract_energy(audio_path, output_path=None, smoothing_alpha=DEFAULT_SMOOTHING_ALPHA):
    try:
        # Load audio (preserve native sampling rate unless specified, but prompt implied simplicity)
        # Using default sr=22050 is often good for features, but let's stick to default for now
        # to ensure it "just works".
        y, sr = librosa.load(audio_path)
        
        # Extract RMS energy, spectral centroid, and onset strength.
        # Use shared hop_length/frame_length to keep frame alignment consistent.
        rms = librosa.feature.rms(
            y=y,
            frame_length=DEFAULT_FRAME_LENGTH,
            hop_length=DEFAULT_HOP_LENGTH
        )[0]
        spectral_centroid = librosa.feature.spectral_centroid(
            y=y,
            sr=sr,
            hop_length=DEFAULT_HOP_LENGTH
        )[0]
        onset_strength = librosa.onset.onset_strength(
            y=y,
            sr=sr,
            hop_length=DEFAULT_HOP_LENGTH
        )

        frame_count = min(len(rms), len(spectral_centroid), len(onset_strength))
        if frame_count == 0:
            raise ValueError("No audio frames were extracted from the input.")

        rms = rms[:frame_count].astype(float)
        spectral_centroid = spectral_centroid[:frame_count].astype(float)
        onset_strength = onset_strength[:frame_count].astype(float)

        rms_smoothed = exponential_smooth(rms.tolist(), smoothing_alpha)
        centroid_smoothed = exponential_smooth(spectral_centroid.tolist(), smoothing_alpha)
        onset_smoothed = exponential_smooth(onset_strength.tolist(), smoothing_alpha)
        
        # Get time points for each frame
        times = librosa.frames_to_time(
            np.arange(frame_count),
            sr=sr,
            hop_length=DEFAULT_HOP_LENGTH
        )
        
        # Structure the output
        output_data = []
        for idx, t in enumerate(times):
            output_data.append({
                "t": float(t),
                "energy": float(rms_smoothed[idx]),
                "spectral_centroid": float(centroid_smoothed[idx]),
                "onset_strength": float(onset_smoothed[idx])
            })
            
        # Output result
        json_output = json.dumps(output_data, indent=2)
        
        if output_path:
            with open(output_path, 'w') as f:
                f.write(json_output)
        else:
            print(json_output)
            
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Extract RMS energy from audio.")
    parser.add_argument("audio_path", help="Path to the input audio file")
    parser.add_argument("--output", help="Path to save the output JSON (optional)")
    parser.add_argument(
        "--smoothing-alpha",
        type=float,
        default=DEFAULT_SMOOTHING_ALPHA,
        help="Exponential smoothing alpha (0-1). Higher values react faster."
    )
    
    args = parser.parse_args()
    
    extract_energy(args.audio_path, args.output, smoothing_alpha=args.smoothing_alpha)
