import argparse
import json
import matplotlib.pyplot as plt
import sys

def plot_energy(json_paths, output_image="energy_plot.png"):
    plt.figure(figsize=(12, 6))
    
    for path in json_paths:
        try:
            with open(path, 'r') as f:
                data = json.load(f)
            
            times = [d['t'] for d in data]
            energies = [d['energy'] for d in data]
            
            plt.plot(times, energies, label=path, alpha=0.7)
        except Exception as e:
            print(f"Error loading {path}: {e}", file=sys.stderr)

    plt.title("Audio Energy over Time")
    plt.xlabel("Time (s)")
    plt.ylabel("RMS Energy")
    plt.grid(True, which='both', linestyle='--', linewidth=0.5)
    plt.legend()
    
    plt.tight_layout()
    plt.savefig(output_image)
    print(f"Plot saved to {output_image}")

    # Basic analysis for stability "check" printed to stdout
    # In a real rigorous check we'd calculate variance between runs
    print("Visual check: Ensure lines overlap and transitions are smooth.")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Plot audio energy from JSON.")
    parser.add_argument("json_files", nargs='+', help="Path(s) to input JSON files")
    parser.add_argument("--output", default="energy_plot.png", help="Output image file")
    
    args = parser.parse_args()
    
    plot_energy(args.json_files, args.output)
