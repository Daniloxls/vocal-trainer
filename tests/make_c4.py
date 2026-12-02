"""Generates tests/fixtures/c4.wav: a steady C4 (261.63 Hz) tone, used as a fake microphone."""
import wave, math, struct, pathlib
out=pathlib.Path(__file__).parent/'fixtures'/'c4.wav'
sr=48000
w=wave.open(str(out),'wb');w.setnchannels(1);w.setsampwidth(2);w.setframerate(sr)
w.writeframes(b''.join(struct.pack('<h',int(9000*math.sin(2*math.pi*261.6256*i/sr))) for i in range(sr*20)))
w.close();print(out)
