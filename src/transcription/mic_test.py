import sounddevice as sd
import numpy as np

def callback(indata, frames, time, status):
    volume_norm = np.linalg.norm(indata) * 10
    print("🎤 Mic Volume:", int(volume_norm))

stream = sd.InputStream(callback=callback)
stream.start()

print("🎤 Listening... Press Ctrl+C to stop")

import time
while True:
    time.sleep(0.1)
