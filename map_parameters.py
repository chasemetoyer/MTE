import argparse
import json
import sys
from collections import deque

DEFAULT_MA_WINDOW = 7
DEFAULT_SCENE_WINDOW_SECONDS = 15.0

CALM_ENERGY_THRESHOLD = 0.3
CALM_ONSET_THRESHOLD = 0.35
INTENSE_ENERGY_THRESHOLD = 0.7
INTENSE_ONSET_THRESHOLD = 0.65
BUILDING_SLOPE_THRESHOLD = 0.15


def moving_average(values, window_size):
    if window_size <= 1:
        return list(values)
    smoothed = []
    window = deque()
    running_sum = 0.0
    for value in values:
        window.append(value)
        running_sum += value
        if len(window) > window_size:
            running_sum -= window.popleft()
        smoothed.append(running_sum / len(window))
    return smoothed


def normalize(values):
    if not values:
        return []
    min_val = min(values)
    max_val = max(values)
    if (max_val - min_val) <= 1e-9:
        return [0.0 for _ in values]
    return [(value - min_val) / (max_val - min_val) for value in values]


def classify_scene(mean_energy, mean_onset, slope):
    if mean_energy < CALM_ENERGY_THRESHOLD and mean_onset < CALM_ONSET_THRESHOLD:
        return "calm"
    if mean_energy > INTENSE_ENERGY_THRESHOLD or mean_onset > INTENSE_ONSET_THRESHOLD:
        return "intense"
    if slope > BUILDING_SLOPE_THRESHOLD:
        return "building"
    return "transition"


def assign_scene_presets(times, energy_values, onset_values, window_seconds):
    if not times:
        return []
    window_seconds = max(window_seconds, 0.1)
    labels = ["transition" for _ in times]
    window_start = 0

    while window_start < len(times):
        window_end = window_start
        window_start_time = times[window_start]
        window_end_time = window_start_time + window_seconds

        while window_end < len(times) and times[window_end] < window_end_time:
            window_end += 1

        window_energy = energy_values[window_start:window_end]
        window_onset = onset_values[window_start:window_end]

        if window_energy:
            mean_energy = sum(window_energy) / len(window_energy)
            mean_onset = sum(window_onset) / len(window_onset) if window_onset else 0.0
            slope = window_energy[-1] - window_energy[0]
            label = classify_scene(mean_energy, mean_onset, slope)

            for idx in range(window_start, window_end):
                labels[idx] = label

        window_start = window_end

    return labels


def map_parameters(input_path, output_path=None, ma_window=DEFAULT_MA_WINDOW, scene_window_seconds=DEFAULT_SCENE_WINDOW_SECONDS):
    try:
        with open(input_path, 'r') as f:
            energy_data = json.load(f)

        if not energy_data:
            raise ValueError("Input JSON contained no frames.")

        times = [entry.get("t", 0.0) for entry in energy_data]
        energy_values = [entry.get("energy", 0.0) for entry in energy_data]
        centroid_values = [entry.get("spectral_centroid", 0.0) for entry in energy_data]
        onset_values = [entry.get("onset_strength", 0.0) for entry in energy_data]

        energy_smoothed = moving_average(energy_values, ma_window)
        centroid_smoothed = moving_average(centroid_values, ma_window)
        onset_smoothed = moving_average(onset_values, ma_window)

        energy_normalized = normalize(energy_smoothed)
        centroid_normalized = normalize(centroid_smoothed)
        onset_normalized = normalize(onset_smoothed)

        scene_presets = assign_scene_presets(
            times,
            energy_normalized,
            onset_normalized,
            scene_window_seconds
        )

        parameter_data = []

        for idx, t in enumerate(times):
            lighting_intensity = energy_normalized[idx]
            fog_density = 1.0 - lighting_intensity
            color_temperature = centroid_normalized[idx]
            wind_strength = onset_normalized[idx]
            scene_preset = scene_presets[idx] if idx < len(scene_presets) else "transition"

            parameter_data.append({
                "t": t,
                "parameters": {
                    "lighting_intensity": lighting_intensity,
                    "fog_density": fog_density,
                    "color_temperature": color_temperature,
                    "wind_strength": wind_strength,
                    "scene_preset": scene_preset
                }
            })

        json_output = json.dumps(parameter_data, indent=2)

        if output_path:
            with open(output_path, 'w') as f:
                f.write(json_output)
            print(f"Parameters saved to {output_path}")
        else:
            print(json_output)

    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Map audio features to world parameters.")
    parser.add_argument("input_json", help="Path to the input energy JSON file")
    parser.add_argument("--output", help="Path to save the output parameter JSON")
    parser.add_argument(
        "--ma-window",
        type=int,
        default=DEFAULT_MA_WINDOW,
        help="Moving average window size (samples)."
    )
    parser.add_argument(
        "--scene-window-seconds",
        type=float,
        default=DEFAULT_SCENE_WINDOW_SECONDS,
        help="Scene detection window size in seconds."
    )

    args = parser.parse_args()

    map_parameters(
        args.input_json,
        args.output,
        ma_window=args.ma_window,
        scene_window_seconds=args.scene_window_seconds
    )
