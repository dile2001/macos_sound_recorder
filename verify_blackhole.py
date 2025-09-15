import sounddevice as sd

print("Checking audio devices...")
print(f"SoundDevice version: {sd.__version__}")

try:
    # Get all audio devices
    devices = sd.query_devices()
    blackhole_found = False

    print("\nAvailable audio devices:")
    print("-" * 50)
    
    for i, device in enumerate(devices):
        print(f"{i}: {device['name']} (inputs: {device['max_input_channels']})")
        if 'blackhole' in device['name'].lower():
            blackhole_found = True
            print(f"  ✓ Found BlackHole at device ID: {i}")

    if not blackhole_found:
        print("\n✗ BlackHole not found. Please check your installation.")
        print("\nMake sure you:")
        print("1. Installed BlackHole from https://github.com/ExistentialAudio/BlackHole")
        print("2. Restarted your computer after installation")
        print("3. Configured Audio MIDI Setup with a Multi-Output device")
    else:
        print("\n✓ BlackHole is ready to use!")

except Exception as e:
    print(f"\nError querying devices: {e}")
    print("\nTroubleshooting steps:")
    print("1. Make sure you have microphone permissions granted to Terminal")
    print("2. Try running: pip install --upgrade sounddevice")
    print("3. Check if there are any other audio applications running that might be blocking access")