"""Narración en Colab con Qwen3-TTS (Apache 2.0): diseña una voz por descripción, sin imitar a nadie, y lee narracion.json -> voz/*.wav
  pip install -U qwen-tts ; python colab_voz.py"""
import gc
import json
import os
import soundfile as sf
import torch
from qwen_tts import Qwen3TTSModel

VOZ = ("Voz masculina joven, de unos 27 años, español latinoamericano neutro, cálida y cercana. Narrador de un video corto de tecnología: "
       "curioso, con energía contenida, dicción clara y ritmo ágil, como si le contara algo increíble a un amigo.")
MUESTRA = "¿Y si te digo que un satélite cabe en una lata? Lo soltamos desde el aire, y mientras cae, nos cuenta todo lo que siente."
abre = lambda n: Qwen3TTSModel.from_pretrained("Qwen/Qwen3-TTS-12Hz-1.7B-" + n, device_map="cuda:0", dtype=torch.float16, attn_implementation="sdpa")
os.makedirs("voz", exist_ok=True)
torch.manual_seed(7)
m = abre("VoiceDesign")
print(m.get_supported_languages())
w, sr = m.generate_voice_design(text=MUESTRA, language="Spanish", instruct=VOZ)
sf.write("voz/muestra.wav", w[0], sr)
del m
gc.collect()
torch.cuda.empty_cache()
m = abre("Base")
guia = m.create_voice_clone_prompt(ref_audio=(w[0], sr), ref_text=MUESTRA, x_vector_only_mode=False)
for x in json.load(open("narracion.json", encoding="utf-8")):
    for i, (t, _) in enumerate(x.get("pausas", [[x.get("voz", x["texto"]), 0]])):
        a, sr = m.generate_voice_clone(text=t, language="Spanish", voice_clone_prompt=guia)
        sf.write(f"voz/{x['toma']}_{i}.wav", a[0], sr)
        print(f"{x['toma']}_{i}: {len(a[0]) / sr:.2f} s de {x['seg']}", flush=True)
