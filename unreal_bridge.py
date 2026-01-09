import unreal
import json
import os

# SETTINGS
JSON_PATH = r"C:\Users\cmeto\Desktop\MTE\control_parameters.json"
ACTOR_NAME = "MusicCube"
SEQUENCE_NAME = "MusicSequence"
ASSET_PATH = "/Game/Generated"
SKY_LIGHT_NAME = "MusicSkyLight"
DIR_LIGHT_NAME = "MusicDirectionalLight"
FOG_ACTOR_NAME = "MusicFog"
WIND_ACTOR_NAME = "MusicWind"

DIRECTIONAL_INTENSITY_BASE = 2.0
DIRECTIONAL_INTENSITY_SCALE = 8.0
FOG_DENSITY_SCALE = 0.05
WIND_STRENGTH_SCALE = 1.0
TEMPERATURE_BLEND = 0.4
TRANSITION_BLEND = 0.7

WARM_TEMPERATURE_COLOR = unreal.LinearColor(1.0, 0.7, 0.4, 1.0)
COOL_TEMPERATURE_COLOR = unreal.LinearColor(0.5, 0.7, 1.0, 1.0)

PRESET_COLORS = {
    "calm": unreal.LinearColor(1.0, 0.85, 0.7, 1.0),
    "building": unreal.LinearColor(1.0, 0.6, 0.35, 1.0),
    "intense": unreal.LinearColor(0.4, 0.5, 1.0, 1.0)
}

PRESET_INTENSITY_MULTIPLIER = {
    "calm": 0.8,
    "building": 1.0,
    "intense": 1.2,
    "transition": 1.0
}

PRESET_FOG_MULTIPLIER = {
    "calm": 1.2,
    "building": 1.0,
    "intense": 0.6,
    "transition": 1.0
}


def clamp(value, minimum=0.0, maximum=1.0):
    return min(max(value, minimum), maximum)


def lerp(start, end, alpha):
    return start + (end - start) * alpha


def lerp_color(color_a, color_b, alpha):
    return unreal.LinearColor(
        lerp(color_a.r, color_b.r, alpha),
        lerp(color_a.g, color_b.g, alpha),
        lerp(color_a.b, color_b.b, alpha),
        1.0
    )


def time_to_frame_number(seconds, frame_rate):
    frame_idx = int(seconds * frame_rate.numerator / frame_rate.denominator)
    return unreal.FrameNumber(frame_idx)


def find_actor_by_label(label):
    actor_subsystem = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    for actor in actor_subsystem.get_all_level_actors():
        try:
            if actor.get_actor_label() == label:
                return actor
        except Exception:
            continue
    return None


def find_first_actor_by_class(actor_class):
    actor_subsystem = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    for actor in actor_subsystem.get_all_level_actors():
        try:
            if actor.is_a(actor_class):
                return actor
        except Exception:
            continue
    return None


def get_component(actor, component_class):
    if not actor:
        return None
    try:
        return actor.get_component_by_class(component_class)
    except Exception:
        return None


def main():
    # 1. Load Data
    if not os.path.exists(JSON_PATH):
        unreal.log_error(f"Could not find JSON at {JSON_PATH}")
        return

    with open(JSON_PATH, 'r') as f:
        data = json.load(f)

    if not data:
        unreal.log_error("Control parameter JSON contains no frames.")
        return

    unreal.log(f"Loaded {len(data)} frames of data.")

    # 2. Setup World
    editor_subsystem = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
    world = editor_subsystem.get_editor_world()
    
    # 3. Spawn or Find Cube
    actor_location = unreal.Vector(0, 0, 100)
    
    # Check if actor exists
    cube_actor = find_actor_by_label(ACTOR_NAME)
            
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
    # Color is driven by spectral centroid with scene preset blending.
    
    # OK, let's create a simple material that has a vector parameter "Color".
    # Since we can't easily create a material graph from scratch in Python minimal script,
    # VALID SHORTCUT: Animate the "LightColor" of a PointLightComponent.
    # Let's add a PointLightComponent to the Cube or just spawn a PointLight.
    
    # Let's spawn a PointLight right above the cube for visualization.
    light_location = actor_location + unreal.Vector(0, 0, 150)
    light_actor = find_actor_by_label(ACTOR_NAME + "_Light")
    if not light_actor:
        light_actor = unreal.EditorLevelLibrary.spawn_actor_from_class(unreal.PointLight, light_location)
        light_actor.set_actor_label(ACTOR_NAME + "_Light")

    light_component = light_actor.light_component

    # Ensure Light is Movable so it can animate dynamically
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

    # Directional Light for scene-wide color temperature control
    directional_light = find_actor_by_label(DIR_LIGHT_NAME)
    if not directional_light:
        directional_light = find_first_actor_by_class(unreal.DirectionalLight)
    if not directional_light:
        directional_light = unreal.EditorLevelLibrary.spawn_actor_from_class(
            unreal.DirectionalLight,
            unreal.Vector(0, 0, 300)
        )
        directional_light.set_actor_label(DIR_LIGHT_NAME)
        unreal.log("Spawned new MusicDirectionalLight.")
    else:
        unreal.log("Found existing DirectionalLight.")

    directional_component = directional_light.light_component
    directional_component.set_mobility(unreal.ComponentMobility.MOVABLE)

    directional_component_binding = level_sequence.add_possessable(directional_component)
    dir_color_track = directional_component_binding.add_track(unreal.MovieSceneColorTrack)
    dir_color_track.set_property_name_and_path("LightColor", "LightColor")

    dir_color_section = dir_color_track.add_section()
    dir_color_section.set_start_frame_seconds(0)
    dir_color_section.set_end_frame_seconds(data[-1]['t'])

    dir_color_channels = dir_color_section.get_all_channels()
    if len(dir_color_channels) < 3:
        unreal.log_error(f"Not enough channels in directional light color track: {len(dir_color_channels)}")
        return

    dir_red_channel = dir_color_channels[0]
    dir_green_channel = dir_color_channels[1]
    dir_blue_channel = dir_color_channels[2]

    dir_intensity_track = directional_component_binding.add_track(unreal.MovieSceneFloatTrack)
    dir_intensity_track.set_property_name_and_path("Intensity", "Intensity")

    dir_intensity_section = dir_intensity_track.add_section()
    dir_intensity_section.set_start_frame_seconds(0)
    dir_intensity_section.set_end_frame_seconds(data[-1]['t'])

    dir_intensity_channel = dir_intensity_section.get_all_channels()[0]

    # Optional scene effects: fog and wind
    fog_density_channel = None
    fog_actor = find_actor_by_label(FOG_ACTOR_NAME)
    if not fog_actor:
        fog_actor = find_first_actor_by_class(unreal.ExponentialHeightFog)
    if not fog_actor:
        fog_actor = unreal.EditorLevelLibrary.spawn_actor_from_class(
            unreal.ExponentialHeightFog,
            unreal.Vector(0, 0, 0)
        )
        fog_actor.set_actor_label(FOG_ACTOR_NAME)
        unreal.log("Spawned new MusicFog.")

    fog_component = get_component(fog_actor, unreal.ExponentialHeightFogComponent)
    if fog_component:
        fog_binding = level_sequence.add_possessable(fog_component)
        fog_track = fog_binding.add_track(unreal.MovieSceneFloatTrack)
        fog_track.set_property_name_and_path("FogDensity", "FogDensity")

        fog_section = fog_track.add_section()
        fog_section.set_start_frame_seconds(0)
        fog_section.set_end_frame_seconds(data[-1]['t'])

        fog_density_channel = fog_section.get_all_channels()[0]
    else:
        unreal.log_warning("No ExponentialHeightFog component found. Skipping fog animation.")

    wind_strength_channel = None
    wind_actor = find_actor_by_label(WIND_ACTOR_NAME)
    if not wind_actor:
        wind_actor = find_first_actor_by_class(unreal.WindDirectionalSource)
    if not wind_actor:
        wind_actor = unreal.EditorLevelLibrary.spawn_actor_from_class(
            unreal.WindDirectionalSource,
            unreal.Vector(0, 0, 300)
        )
        wind_actor.set_actor_label(WIND_ACTOR_NAME)
        unreal.log("Spawned new MusicWind.")

    wind_component = get_component(wind_actor, unreal.WindDirectionalSourceComponent)
    if wind_component:
        wind_binding = level_sequence.add_possessable(wind_component)
        wind_track = wind_binding.add_track(unreal.MovieSceneFloatTrack)
        wind_track.set_property_name_and_path("Strength", "Strength")

        wind_section = wind_track.add_section()
        wind_section.set_start_frame_seconds(0)
        wind_section.set_end_frame_seconds(data[-1]['t'])

        wind_strength_channel = wind_section.get_all_channels()[0]
    else:
        unreal.log_warning("No WindDirectionalSource component found. Skipping wind animation.")
    
    frame_rate = level_sequence.get_display_rate()
    last_preset_color = PRESET_COLORS.get("building", WARM_TEMPERATURE_COLOR)

    for entry in data:
        t = entry['t']
        params = entry['parameters']

        lighting_intensity = clamp(params.get('lighting_intensity', 0.0))
        color_temperature = clamp(params.get('color_temperature', 0.0))
        fog_density = clamp(params.get('fog_density', 0.0))
        wind_strength = clamp(params.get('wind_strength', 0.0))
        scene_preset = params.get('scene_preset', 'transition')

        temperature_color = lerp_color(WARM_TEMPERATURE_COLOR, COOL_TEMPERATURE_COLOR, color_temperature)

        preset_color = PRESET_COLORS.get(scene_preset)
        if preset_color:
            last_preset_color = preset_color
        else:
            preset_color = last_preset_color or WARM_TEMPERATURE_COLOR

        blend_factor = TRANSITION_BLEND if scene_preset == "transition" else TEMPERATURE_BLEND
        final_color = lerp_color(preset_color, temperature_color, blend_factor)

        r_val = final_color.r
        g_val = final_color.g
        b_val = final_color.b

        intensity_multiplier = PRESET_INTENSITY_MULTIPLIER.get(scene_preset, 1.0)
        fog_multiplier = PRESET_FOG_MULTIPLIER.get(scene_preset, 1.0)

        dir_intensity = (DIRECTIONAL_INTENSITY_BASE + (lighting_intensity * DIRECTIONAL_INTENSITY_SCALE))
        dir_intensity *= intensity_multiplier

        fog_value = clamp(fog_density * fog_multiplier) * FOG_DENSITY_SCALE
        wind_value = wind_strength * WIND_STRENGTH_SCALE

        frame_number = time_to_frame_number(t, frame_rate)

        # Point light color
        red_channel.add_key(frame_number, r_val)
        green_channel.add_key(frame_number, g_val)
        blue_channel.add_key(frame_number, b_val)

        # Directional light color and intensity
        dir_red_channel.add_key(frame_number, r_val)
        dir_green_channel.add_key(frame_number, g_val)
        dir_blue_channel.add_key(frame_number, b_val)
        dir_intensity_channel.add_key(frame_number, dir_intensity)

        if fog_density_channel:
            fog_density_channel.add_key(frame_number, fog_value)

        if wind_strength_channel:
            wind_strength_channel.add_key(frame_number, wind_value)
        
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
        
        frame_number = time_to_frame_number(t, frame_rate)
        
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
    sky_actor = find_actor_by_label(SKY_LIGHT_NAME)
    if not sky_actor:
        # Spawn new one
        sky_actor = unreal.EditorLevelLibrary.spawn_actor_from_class(unreal.SkyLight, unreal.Vector(0,0,500))
        sky_actor.set_actor_label(SKY_LIGHT_NAME)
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
        
        frame_number = time_to_frame_number(t, frame_rate)
        
        intensity_channel.add_key(frame_number, sky_val)

    unreal.log("Added Sky Light Intensity animation (Boosted).")
            
    unreal.log("Level Sequence 'MusicSequence' created successfully!")

if __name__ == "__main__":
    main()
