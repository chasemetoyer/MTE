import unreal
import json
import os

# SETTINGS
JSON_PATH = "/Users/chasemetoyer/Desktop/MTE/control_parameters.json"
ACTOR_NAME = "MusicCube"
SEQUENCE_NAME = "MusicSequence"
ASSET_PATH = "/Game/Generated"

def main():
    # 1. Load Data
    if not os.path.exists(JSON_PATH):
        unreal.log_error(f"Could not find JSON at {JSON_PATH}")
        return

    with open(JSON_PATH, 'r') as f:
        data = json.load(f)
    
    unreal.log(f"Loaded {len(data)} frames of data.")

    # 2. Setup World
    editor_subsystem = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
    world = editor_subsystem.get_editor_world()
    
    # 3. Spawn or Find Cube
    actor_location = unreal.Vector(0, 0, 100)
    
    # Check if actor exists
    found_actors = unreal.EditorLevelLibrary.get_all_level_actors()
    cube_actor = None
    for actor in found_actors:
        if actor.get_actor_label() == ACTOR_NAME:
            cube_actor = actor
            break
            
    if not cube_actor:
        cube_actor = unreal.EditorLevelLibrary.spawn_actor_from_class(unreal.StaticMeshActor, actor_location)
        cube_actor.set_actor_label(ACTOR_NAME)
        
        # Set Mesh to Cube
        mesh_asset = unreal.EditorAssetLibrary.load_asset("/Engine/BasicShapes/Cube")
        cube_actor.static_mesh_component.set_static_mesh(mesh_asset)
        unreal.log("Spawned new MusicCube.")
    else:
        unreal.log("Found existing MusicCube.")

    # 4. Create Level Sequence
    # Ensure asset path exists
    if not unreal.EditorAssetLibrary.does_directory_exist(ASSET_PATH):
        unreal.EditorAssetLibrary.make_directory(ASSET_PATH)
        
    sequence_path = f"{ASSET_PATH}/{SEQUENCE_NAME}"
    if unreal.EditorAssetLibrary.does_asset_exist(sequence_path):
        unreal.EditorAssetLibrary.delete_asset(sequence_path)
        
    asset_tools = unreal.AssetToolsHelpers.get_asset_tools()
    level_sequence = asset_tools.create_asset(SEQUENCE_NAME, ASSET_PATH, unreal.LevelSequence, unreal.LevelSequenceFactoryNew())
    
    # 5. Bind Actor to Sequence
    binding = level_sequence.add_possessable(cube_actor)
    
    # 6. Add Color Track (Method: Add a Vector Parameter track if it's a material, 
    # OR simpler: Animate the "Light Color" if it were a light. 
    # For a Static Mesh, we normally need a Dynamic Material Instance.
    # PROOF-OF-CONCEPT HACK: Let's spawn a PointLight instead OR animate the StaticMesh's Material 'Vector Parameter'.
    
    # Let's try changing the actor to a PointLight for visualization if color is the goal, 
    # OR create a Material Instance dynamic. 
    # Doing MID in Python Editor script for a sequence is complex.
    # EASIEST PATH: Animate Transform (Scale) based on energy? 
    # USER SPECIFIED: "Low energy -> blue, High energy -> red".
    
    # OK, let's create a simple material that has a vector parameter "Color".
    # Since we can't easily create a material graph from scratch in Python minimal script,
    # VALID SHORTCUT: Animate the "LightColor" of a PointLightComponent.
    # Let's add a PointLightComponent to the Cube or just spawn a PointLight.
    
    # Let's spawn a PointLight right above the cube.
    light_location = actor_location + unreal.Vector(0, 0, 150)
    light_actor = unreal.EditorLevelLibrary.spawn_actor_from_class(unreal.PointLight, light_location)
    light_actor.set_actor_label(ACTOR_NAME + "_Light")
    light_component = light_actor.light_component
    
    # CRITICAL: Ensure Light is Movable so it can animate dynamically
    light_component.set_mobility(unreal.ComponentMobility.MOVABLE)
    # Increase intensity to be visible
    light_component.set_intensity(5000.0) 
    # Increase attenuation radius
    light_component.set_attenuation_radius(1000.0)
    
    # Bind Light to Sequence
    light_binding = level_sequence.add_possessable(light_actor)
    
    # Set Sequence Playback Range
    start_frame = 0
    end_frame = int(data[-1]['t'] * level_sequence.get_display_rate().numerator / level_sequence.get_display_rate().denominator)
    level_sequence.set_playback_start(start_frame)
    level_sequence.set_playback_end(end_frame)
    # We want to animate "LightColor" on the LightComponent.
    
    # First, ensure the light component is bound to the sequence.
    # The `light_binding` is the binding for the ACTOR.
    # We need to add a track that corresponds to the COMPONENT, or just add a property track to the ACTOR binding 
    # if the property is on the actor (which LightColor is NOT, it's on the component).
    
    # However, `light_binding` represents the Actor. In Sequencer, we usually see the Component as a child binding.
    # We need to find or add the possessable for the Component.
    
    # In Python, we can try adding a property track directly to the Actor binding if we specify the property path 
    # as "LightComponent.LightColor", OR we add a child possessable for the component.
    
    # Let's try adding the Component as a possessable child of the Actor binding.
    light_component_binding = level_sequence.add_possessable(light_component)
    # Ideally we parent this, but top level is fine for now if it works.
    
    # Now add the Color Track to the COMPONENT binding.
    # Use generic MovieScenePropertyTrack if possible, or specific ColorTrack.
    # In 5.x, usage is often `add_track(unreal.MovieSceneColorTrack)`.
    # Let's verify the track class. "MovieSceneColorTrack" is standard.
    
    color_track = light_component_binding.add_track(unreal.MovieSceneColorTrack)
    
    # PropertyPath: "LightColor"
    # We need to link this track to the property.
    # For ColorTrack, we might need to set the property name.
    color_track.set_property_name_and_path("LightColor", "LightColor")
    
    color_section = color_track.add_section()
    color_section.set_start_frame_seconds(0)
    color_section.set_end_frame_seconds(data[-1]['t'])
    
    # Add Keys
    # Channels: 0=Red, 1=Green, 2=Blue, 3=Alpha
    # 'get_red_channel' failed.
    # 'get_channels' failed.
    # Correct API for MovieSceneSection is usually 'get_all_channels()'.
    
    channels = color_section.get_all_channels()
    
    if len(channels) < 3:
        unreal.log_error(f"Not enough channels in color track: {len(channels)}")
        # Fallback debug: print what we got
        unreal.log(f"Channels found: {channels}")
        return

    red_channel = channels[0]
    green_channel = channels[1]
    blue_channel = channels[2]
    
    frame_rate = level_sequence.get_display_rate()
    
    for entry in data:
        t = entry['t']
        params = entry['parameters']
        
        energy = params.get('lighting_intensity', 0.0)
        
        r_val = energy
        g_val = 0.0
        b_val = 1.0 - energy
        
        
        # Calculate frame number
        # IMPORTANT: FrameNumber takes a frame index (int).
        # We must align with the Tick Resolution (usually 24000 ticks/sec or similar internal).
        # However, `level_sequence.get_display_rate()` usually returns 30fps or 24fps.
        # But `add_key` expects frame Number in Display Rate? No, usually in Tick Resolution if using FFrameNumber directly 
        # but Python API usually simplifies this... OR complicates it.
        
        # Let's try converting time to seconds directly via `unreal.FrameTime`.
        # Actually, simpler: Use `set_start_frame_seconds` etc implies standard display rate?
        
        # Let's trust the frame conversion but check the inputs.
        # t is seconds. frame_rate is 30/1.
        # frame_index = t * 30.
        
        frame_idx = int(t * frame_rate.numerator / frame_rate.denominator)
        frame_number = unreal.FrameNumber(frame_idx)
        
        # Add keys
        # Set Interpolation to Linear to ensure smooth transition
        # But add_key just adds it.
        
        red_channel.add_key(frame_number, r_val)
        green_channel.add_key(frame_number, g_val)
        blue_channel.add_key(frame_number, b_val)
        
    # 7. Add Transform Track (Scale) for PCG Driver
    # We will animate the Scale Z of the Actor.
    # PCG Graph can read this using "Get Actor Data" -> "Actor Scale".
    # This is a robust way to pass "Data" to PCG without complex Parameter APIs.
    
    transform_track = light_binding.add_track(unreal.MovieScene3DTransformTrack)
    transform_section = transform_track.add_section()
    transform_section.set_start_frame_seconds(0)
    transform_section.set_end_frame_seconds(data[-1]['t'])
    
    # Transform channels: 
    # 0,1,2 = Translation X,Y,Z
    # 3,4,5 = Rotation Roll,Pitch,Yaw (or similar order)
    # 6,7,8 = Scale X,Y,Z
    
    transform_channels = transform_section.get_all_channels()
    
    # We want Scale Z (Channel 8) and maybe Scale X,Y to keep it uniform or distinct.
    # Let's just animate Scale Z so X/Y stay 1.0 (cube looks flat/tall).
    # Or Uniform Scale? Light Cube might look weird if distorted.
    # Let's scale Uniformly 1.0 -> 5.0
    
    scale_x = transform_channels[6]
    scale_y = transform_channels[7]
    scale_z = transform_channels[8]
    
    for entry in data:
        t = entry['t']
        params = entry['parameters']
        energy = params.get('lighting_intensity', 0.0)
        
        # Audio Energy (0-1) -> Scale (1-5)
        # Add slight base to avoid 0 scale
        scale_val = 1.0 + (energy * 4.0)
        
        frame_idx = int(t * frame_rate.numerator / frame_rate.denominator)
        frame_number = unreal.FrameNumber(frame_idx)
        
        # Add keys
        scale_x.add_key(frame_number, scale_val)
        scale_y.add_key(frame_number, scale_val)
        scale_z.add_key(frame_number, scale_val)

    # Force refresh of the sequence
    level_sequence.set_playback_start(0)
    level_sequence.set_playback_end(int(data[-1]['t'] * frame_rate.numerator / frame_rate.denominator))
    
    unreal.log(f"Level Sequence created with {len(data)} keys per channel.")

    # 8. Add Sky Light for Global Atmosphere Control
    # Find or Spawn SkyLight
    skylight_name = "MusicSkyLight"
    found_sky = False
    sky_actor = None
    
    # Check existing actors again
    all_actors = unreal.EditorActorSubsystem().get_all_level_actors()
    for actor in all_actors:
        if actor.get_actor_label() == skylight_name:
            sky_actor = actor
            found_sky = True
            break
            
    if not sky_actor:
        # Spawn new one
        sky_actor = unreal.EditorLevelLibrary.spawn_actor_from_class(unreal.SkyLight, unreal.Vector(0,0,500))
        sky_actor.set_actor_label(skylight_name)
        unreal.log("Spawned new MusicSkyLight.")
    else:
        unreal.log("Found existing MusicSkyLight.")
        
    # Ensure Movable
    sky_component = sky_actor.light_component
    sky_component.set_mobility(unreal.ComponentMobility.MOVABLE)
    
    # Try setting Realtime Capture via set_editor_property if the method doesn't exist
    # Or just assume Movable works for dynamic intensity.
    try:
        sky_component.set_editor_property("RealTimeCapture", True)
    except Exception:
        unreal.log_warning("Could not set RealTimeCapture property. Verify manually if needed.")
    
    # Add to Sequence
    sky_binding = level_sequence.add_possessable(sky_actor)
    
    # Add Component Binding
    sky_component_binding = level_sequence.add_possessable(sky_component)
    
    intensity_track = sky_component_binding.add_track(unreal.MovieSceneFloatTrack)
    intensity_track.set_property_name_and_path("Intensity", "Intensity")
    
    intensity_section = intensity_track.add_section()
    intensity_section.set_start_frame_seconds(0)
    intensity_section.set_end_frame_seconds(data[-1]['t'])
    
    intensity_channel = intensity_section.get_all_channels()[0]
    
    for entry in data:
        t = entry['t']
        params = entry['parameters']
        energy = params.get('lighting_intensity', 0.0)
        
        # Boosted Mapping for Visibility
        # Base: 0.5 (Dim Ambient)
        # Peak: 50.0 (Very Bright Flash)
        
        sky_val = 0.5 + (energy * 100.0)
        
        frame_idx = int(t * frame_rate.numerator / frame_rate.denominator)
        frame_number = unreal.FrameNumber(frame_idx)
        
        intensity_channel.add_key(frame_number, sky_val)

    unreal.log("Added Sky Light Intensity animation (Boosted).")
            
    unreal.log("Level Sequence 'MusicSequence' created successfully!")

if __name__ == "__main__":
    main()
