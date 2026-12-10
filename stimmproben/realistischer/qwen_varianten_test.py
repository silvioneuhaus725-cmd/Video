import time, torch, soundfile as sf, sys
from qwen_tts import Qwen3TTSModel
torch.set_num_threads(4)
out = sys.argv[1]
REF = ("Ey, das musst du dir anhören. Ich hab gestern was gelesen, und, ehrlich, ich war echt baff. "
       "Also, stell dir vor, du liegst abends im Bett, und dein Körper macht da Sachen, von denen du keine Ahnung hast. Krass, oder?")
INS = {
 "D": "Deutscher Mann, Mitte zwanzig, Muttersprachler. Spricht völlig spontan und ungezwungen wie in einer Sprachnachricht an einen guten Freund: "
      "hörbares Einatmen vor neuen Sätzen, wechselndes Tempo, mal schneller, mal nachdenklich langsamer, echte Emotion, ehrliches Staunen. Nicht perfekt, kein Sprecher, kein Vorleseton.",
 "E": "Junger deutscher Podcaster, Ende zwanzig, warme, tiefe, leicht heisere Stimme, sitzt nah am Mikrofon. Erzählt entspannt und persönlich, "
      "mit natürlichen Pausen, leisem Atmen, spürbarer Neugier und einem Lächeln in der Stimme, bei ernsten Stellen ruhiger und eindringlicher.",
 "F": "Deutscher Mann, etwa fünfundzwanzig, lebhafter YouTuber, der seinen Zuschauern begeistert etwas Verrücktes erzählt. Ausdrucksstarke Betonung, "
      "natürliche Atemgeräusche, spontaner Sprechrhythmus mit kleinen Pausen, klingt wie ein echter Mensch, nicht wie eine Ansage.",
}
vd = Qwen3TTSModel.from_pretrained("Qwen/Qwen3-TTS-12Hz-1.7B-VoiceDesign", device_map="cpu", dtype=torch.float32)
for k, ins in INS.items():
    t = time.time(); torch.manual_seed(11)
    w, sr = vd.generate_voice_design(text=REF, instruct=ins, language="German")
    sf.write(f"{out}/ref_{k}.wav", w[0], sr); print("ref", k, round(time.time()-t), flush=True)
del vd
base = Qwen3TTSModel.from_pretrained("Qwen/Qwen3-TTS-12Hz-1.7B-Base", device_map="cpu", dtype=torch.float32)
paras = open(f"{out}/script.txt", encoding="utf-8").read().strip().split("\n\n")
for k in INS:
    prompt = base.create_voice_clone_prompt(ref_audio=f"{out}/ref_{k}.wav", ref_text=REF)
    for i, p in enumerate(paras):
        t = time.time(); torch.manual_seed(1)
        w, sr = base.generate_voice_clone(text=p, language="German", voice_clone_prompt=prompt)
        sf.write(f"{out}/{k}_p{i}.wav", w[0], sr); print(k, i, round(time.time()-t), round(len(w[0])/sr,1), flush=True)
