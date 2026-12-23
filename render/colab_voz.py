"""Narración en Colab con Qwen3-TTS (Apache 2.0): diseña voces por descripción, sin imitar a nadie, y lee narracion.json -> voz_<nombre>/NN.wav
  pip install -U qwen-tts ; python colab_voz.py [ella|el]     (conserva las frases que ya existen)"""
import gc
import json
import os
import sys
import soundfile as sf
import torch
from qwen_tts import Qwen3TTSModel

VOCES = {"el": "Hombre joven de 25 años, español latinoamericano, voz cálida y brillante. Locutor de reels de ciencia: muy expresivo, emocionado y con intriga, sonríe al hablar, ritmo rápido, sube y baja la entonación con ganas, nada monótono.",
         "ella": "Mujer joven de 25 años, español latinoamericano, voz clara y cálida. Locutora de reels de ciencia: muy expresiva, emocionada y con intriga, sonríe al hablar, ritmo rápido, sube y baja la entonación con ganas, nada monótona."}
VOCES = {n: d for n, d in VOCES.items() if n in (sys.argv[1:] or VOCES)}
MUESTRA = "¿Y si te digo que un satélite cabe en una lata? ¡Mira esto! Lo soltamos desde el aire y, mientras cae... ¡nos cuenta todo lo que siente!"
abre = lambda n: Qwen3TTSModel.from_pretrained("Qwen/Qwen3-TTS-12Hz-1.7B-" + n, device_map="cuda:0", dtype=torch.float16, attn_implementation="sdpa")
m, guias = abre("VoiceDesign"), {}
for n, d in VOCES.items():
    os.makedirs(f"voz_{n}", exist_ok=True)
    torch.manual_seed(11)
    w, sr = m.generate_voice_design(text=MUESTRA, language="Spanish", instruct=d)
    guias[n] = (w[0], sr)
del m
gc.collect()
torch.cuda.empty_cache()
m = abre("Base")
for n, g in guias.items():
    guia = m.create_voice_clone_prompt(ref_audio=g, ref_text=MUESTRA, x_vector_only_mode=False)
    for i, x in enumerate(json.load(open("narracion.json", encoding="utf-8"))["frases"]):
        if os.path.exists(f"voz_{n}/{i:02d}.wav"):
            continue
        mejor = None
        for intento in range(3):                                            # se queda con la toma que mejor cabe
            torch.manual_seed(100 * intento + i)
            a, sr = m.generate_voice_clone(text=x.get("voz", x["texto"]), language="Spanish", voice_clone_prompt=guia, max_new_tokens=160)
            d = len(a[0]) / sr
            falta = max(0, d - x["max"]) + max(0, 0.45 * x["max"] - d)
            if mejor is None or falta < mejor[0]:
                mejor = (falta, a[0], d)
            if falta == 0:
                break
        sf.write(f"voz_{n}/{i:02d}.wav", mejor[1], sr)
        print(f"{n} {i:02d} {x['toma']}: {mejor[2]:.2f} s de {x['max']}", flush=True)
