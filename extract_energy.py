import argparse
import librosa
import numpy as np
import json
import sys

def extract_energy(audio_path, output_path=None):
    try:
        # Load audio (preserve native sampling rate unless specified, but prompt implied simplicity)
        # Using default sr=22050 is often good for features, but let's stick to default for now
        # to ensure it "just works".
        y, sr = librosa.load(audio_path)
        
        # Extract RMS energy
        # frame_length and hop_length can be tuned, but defaults are reasonable for "step 1"
        rms = librosa.feature.rms(y=y)[0]
        
        # Get time points for each frame
        times = librosa.times_like(rms, sr=sr)
        
        # Structure the output
        output_data = []
        for t, energy in zip(times, rms):
            output_data.append({
                "t": float(t),
                "energy": float(energy)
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
    
    args = parser.parse_args()
    
    extract_energy(args.audio_path, args.output)
