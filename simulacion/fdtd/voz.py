"""Narracion con Qwen3-TTS clonando la voz «Documental» ya usada (ref.wav, creada con IA). Deja v0..v6.wav y la mejor de 4 tomas por frase."""
import os

import librosa
import numpy as np
import soundfile as sf
import torch
from qwen_tts import Qwen3TTSModel

FR = ["LoRa es una comunicación por radio de largo alcance y bajo consumo.", "Sin acople de impedancias, la antena de este diseño refleja casi toda la señal.",
      "El circuito pi hace el acople con una bobina y dos capacitores.", "En la carta de Smith, el centro es el acople ideal.",
      "Con acople de impedancias, llega más potencia a la antena.", "A novecientos quince megahercios, cada onda mide unos treinta y tres centímetros.", "Seguinos para aprender más."]
m = Qwen3TTSModel.from_pretrained("Qwen/Qwen3-TTS-12Hz-1.7B-Base", device_map="cuda:0", dtype=torch.float16, attn_implementation="sdpa")
g = m.create_voice_clone_prompt(ref_audio="ref.wav", x_vector_only_mode=True)
for i, x in enumerate(FR):
    if os.path.exists(f"v{i}.wav"):
        continue
    mejor = None
    for k in range(4):
        torch.manual_seed(100 * k + i)
        a, sr = m.generate_voice_clone(text=x, language="Spanish", voice_clone_prompt=g, max_new_tokens=160)
        a = np.asarray(a[0], np.float32)
        y, _ = librosa.effects.trim(a, top_db=35)
        d, silabas = len(y) / sr, sum(c in "aeiouáéíóú" for c in x.lower())
        n = -abs(silabas / d - 6.6)                            # ritmo de locucion: ni atropellada ni lenta
        if mejor is None or n > mejor[0]:
            mejor = (n, y, d)
    sf.write(f"v{i}.wav", mejor[1], sr)
    print(i, f"{mejor[2]:.2f} s", x, flush=True)
