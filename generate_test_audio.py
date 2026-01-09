import numpy as np
import soundfile as sf
import os

def generate_sine_wave(filename, duration=5.0, sr=22050, freq=440.0):
    t = np.linspace(0, duration, int(sr * duration), endpoint=False)
    
    # Create a sine wave with varying amplitude
    # 0-2s: Silence
    # 2-3s: Full volume (1.0)
    # 3-5s: Half volume (0.5)
    
    audio = np.zeros_like(t)
    
    # Segment 1: Silence (already zeros)
    
    # Segment 2: Full volume
    segment2_mask = (t >= 2.0) & (t < 3.0)
    audio[segment2_mask] = np.sin(2 * np.pi * freq * t[segment2_mask])
    
    # Segment 3: Half volume
    segment3_mask = (t >= 3.0)
    audio[segment3_mask] = 0.5 * np.sin(2 * np.pi * freq * t[segment3_mask])
    
    sf.write(filename, audio, sr)
    print(f"Generated test audio: {filename}")

if __name__ == "__main__":
    generate_sine_wave("test_audio.wav")
