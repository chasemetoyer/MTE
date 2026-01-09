# MTE - Music To Environment

A research project exploring controllable mappings from audio-derived embeddings to persistent world-generation parameters in Unreal Engine.

## Overview

This pipeline extracts audio features (RMS energy) and translates them into control parameters that drive real-time visualizations in Unreal Engine 5.

```
Audio File → Energy Extraction → Parameter Mapping → Unreal Engine Animation
```

## Features

- **Deterministic Audio Analysis**: Bit-identical outputs on repeated runs
- **Flexible Parameter Mapping**: Energy → Lighting, Fog, Color, Scale
- **Unreal Engine Integration**: Automated Level Sequence generation via Python

## Pipeline

| Step | Script | Input | Output |
|------|--------|-------|--------|
| 1 | `extract_energy.py` | `.mp3`/`.wav` | `*_energy.json` |
| 2 | `map_parameters.py` | `*_energy.json` | `control_parameters.json` |
| 3 | `unreal_bridge.py` | `control_parameters.json` | Unreal Level Sequence |

## Setup

```bash
# Create virtual environment
python -m venv .venv
source .venv/bin/activate  # macOS/Linux

# Install dependencies
pip install -r requirements.txt
```

## Usage

### 1. Extract Energy from Audio

```bash
python extract_energy.py your_audio.mp3 output_energy.json
```

### 2. Map to Control Parameters

```bash
python map_parameters.py output_energy.json control_parameters.json
```

### 3. Generate Unreal Animation

In Unreal Engine's Python console (Output Log → Cmd dropdown → Python):

```python
filename = "/path/to/MTE/unreal_bridge.py"
with open(filename) as f: exec(f.read())
```

Then open `/Game/Generated/MusicSequence` and play.

## Unreal Requirements

- Unreal Engine 5.x
- **Python Editor Script Plugin** enabled
- Project with basic lighting setup

## File Structure

```
MTE/
├── extract_energy.py      # Audio → RMS energy JSON
├── map_parameters.py      # Energy → control parameters
├── plot_energy.py         # Visualization utility
├── unreal_bridge.py       # Unreal Sequence generator
├── generate_test_audio.py # Synthetic test audio
├── requirements.txt
└── .gitignore
```

## Parameter Mappings

| Audio Feature | World Parameter | Relationship |
|---------------|-----------------|--------------|
| Energy (High) | Lighting Intensity | Bright |
| Energy (Low)  | Fog Density | Dense |
| Energy (High) | Light Color | Red |
| Energy (Low)  | Light Color | Blue |

## License

Research / Educational Use
