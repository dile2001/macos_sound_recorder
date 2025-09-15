import sounddevice as sd
import soundfile as sf
import numpy as np

# Find BlackHole device
devices = sd.query_devices()
blackhole_id = None

for i, device in enumerate(devices):
    if 'blackhole' in device['name'].lower():
        blackhole_id = i
        break

if blackhole_id is None:
    print("BlackHole not found!")
    exit()

# Record 5 seconds of audio
print("Recording 5 seconds of audio...")
duration = 5  # seconds
sample_rate = 44100

recording = sd.rec(
    int(duration * sample_rate),
    samplerate=sample_rate,
    channels=2,
    device=blackhole_id
)
sd.wait()  # Wait until recording is finished

# Save the recording
sf.write('test_recording.wav', recording, sample_rate)
print("Recording saved as 'test_recording.wav'. Please play it back to verify it worked.")