# Simulación de la antena LoRa (915 MHz)

![Patrón y campo](antena_lora.png)

`mom.py` (método de momentos de hilo fino) · `antena_lora.py` (modelo y variantes) · `dibujar.py` (figura y `campo_lora.npz`).

- **Verificado:** el dipolo de media onda da 2,17 dBi (teoría 2,15) y la potencia se conserva (1,000).
- **Calculado:** con las medidas supuestas (Ø5,4 × 17 mm, 12 vueltas, 184 mm de hilo contando pata y brazo) la resonancia cae cerca de 740 MHz. A 915 MHz entra alrededor del 1 % de la potencia sobre 50 Ω: unos 17 a 19 dB de pérdida.
- Con el mismo paso, 12,5–13 mm de alto resuenan a 915 MHz con la OBCC sola. La PDS y los sensores vuelven a desafinarla: hace falta ajustar la red pi (R3, R4, R5) con VNA.
- La forma de la radiación es casi igual en todas direcciones: de −2,6 a 1,4 dBi en el horizonte.
- **Supuesto o ausente:** medidas de la antena, FR4, PETG, batería, tornillos y cables. La resistencia es baja (5 a 50 Ω), así que el desajuste exacto cambia con el modelo. Nada está medido.

## Campo en el tiempo (FDTD en GPU)

![|E| al final del cuarto ciclo](fdtd/campo_cuadro_final.png)

`fdtd/antena_lora_fdtd.ipynb` corre en Colab (T4): 4 ciclos en unos 45 s y el video en 1 min. Se arma con `fdtd/arma.py`; `exporta.py` saca el cobre de KiCad (`obcc.json`).

- **Modelo:** polígonos reales de cobre, vías, FR4 (εr 4,3; tan δ 0,02) y el resorte de `pcb/lib/antena.py`; celda de 0,32 mm; fuente de 50 Ω y 50 mW entre los pads 9 y 10 del radio; R3 como puente, R4 y R5 sin montar.
- **Calculado:** en el radio, Z(915 MHz) = 4,8 − j155 Ω; entra el 3,5 % de la potencia, contando la que se pierde en el FR4. Resonancia en 672 MHz.
- **Frente a `mom.py`** (22 + j557 Ω, 1,4 %): aquel calcula en la pata del resorte, en aire y sin la pista. Una capacidad de pista cercana a 1,2 pF explicaría el cambio de signo; es una estimación.
- **Sin comprobar:** convergencia de la malla. El hilo queda escalonado, así que la resonancia puede moverse.
- **Ausente:** módulos, otras placas, batería, carcasa y pérdidas del metal. Nada está medido.
