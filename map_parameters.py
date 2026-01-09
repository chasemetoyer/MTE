import argparse
import json
import sys

def map_parameters(input_path, output_path=None):
    try:
        with open(input_path, 'r') as f:
            energy_data = json.load(f)
        
        parameter_data = []
        
        for entry in energy_data:
            t = entry['t']
            energy = entry['energy']
            
            # Control Logic:
            # "Audio does not generate assets. Audio controls parameters."
            # Lighting follows energy (louder = brighter)
            # Fog is inverse of energy (louder = clearer, quieter = foggier)
            
            # Clamp energy to 0.0-1.0 just in case, though RMS is usually low
            # Ideally we might normalize based on max energy, but for now absolute mapping
            # is a good starting point for a "control vector".
            
            normalized_energy = min(max(energy, 0.0), 1.0)
            
            # Optional: Scale energy if it's too low to be visible. 
            # For now, raw mapping as requested.
            
            lighting_intensity = normalized_energy
            fog_density = 1.0 - normalized_energy
            
            parameter_data.append({
                "t": t,
                "parameters": {
                    "lighting_intensity": lighting_intensity,
                    "fog_density": fog_density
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
    parser = argparse.ArgumentParser(description="Map audio energy to world parameters.")
    parser.add_argument("input_json", help="Path to the input energy JSON file")
    parser.add_argument("--output", help="Path to save the output parameter JSON")
    
    args = parser.parse_args()
    
    map_parameters(args.input_json, args.output)
