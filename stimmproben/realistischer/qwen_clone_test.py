import time, torch, soundfile as sf, sys
from qwen_tts import Qwen3TTSModel
torch.set_num_threads(4)
out = sys.argv[1]
REF_TEXT = "Hey, weißt du eigentlich, was in deinem Körper passiert, wenn du nachts nicht schläfst? Ich sag's dir: Es ist ziemlich verrückt."
INS = ("Deutscher Mann Mitte zwanzig, Muttersprachler, warme, leicht raue Stimme. Er erzählt locker und lebendig, "
       "als würde er einem Freund etwas Spannendes erzählen, mit natürlichen kleinen Pausen, Betonung und einem Lächeln in der Stimme. Kein Vorleseton.")
t = time.time()
vd = Qwen3TTSModel.from_pretrained("Qwen/Qwen3-TTS-12Hz-1.7B-VoiceDesign", device_map="cpu", dtype=torch.float32)
torch.manual_seed(7)
w, sr = vd.generate_voice_design(text=REF_TEXT, instruct=INS, language="German")
sf.write(f"{out}/ref.wav", w[0], sr); print("ref", round(time.time()-t), flush=True)
del vd
base = Qwen3TTSModel.from_pretrained("Qwen/Qwen3-TTS-12Hz-1.7B-Base", device_map="cpu", dtype=torch.float32)
prompt = base.create_voice_clone_prompt(ref_audio=f"{out}/ref.wav", ref_text=REF_TEXT)
paras = open(f"{out}/script.txt", encoding="utf-8").read().strip().split("\n\n")
for i, p in enumerate(paras):
    t = time.time(); torch.manual_seed(1)
    w, sr = base.generate_voice_clone(text=p, language="German", voice_clone_prompt=prompt)
    sf.write(f"{out}/p{i:02d}.wav", w[0], sr)
    print(i, round(time.time()-t), "s ->", round(len(w[0])/sr,1), "s", flush=True)
