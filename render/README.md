# Render realista del CanSat (versión beta)

Autor: Aarón Salas · Coautor: Claude (Anthropic)

| Imagen | Qué muestra |
|---|---|
| `salidas/portada.png` | CanSat ensamblado |
| `salidas/despiece.png` | Todas las piezas, con rótulos |
| `salidas/explosionada.png` | Orden de montaje sobre el eje |
| `salidas/electronica.png` | Los tres módulos y el backplane |
| `salidas/detalle.png` | Primer plano de la OBCC y los sensores |

## Cómo se repite

Desde la raíz del proyecto (`blender` = Blender 5.2):

```sh
venv/Scripts/python.exe render/mecanica_export.py      # mallas desde el CAD
blender -b --python render/mecanica.py                 # build/mecanica.blend
# las placas necesitan antes un GLB de kicad-cli por placa: orden exacta al inicio de placas.py
blender -b --python render/placas.py                   # build/placas.blend
blender -b --factory-startup --python render/escena.py # build/cansat.blend y anclas.json
# En Colab con GPU: subir cansat.blend y colab_render.py
#   !python colab_render.py --escala 25 --muestras 64    (prueba)
#   !python colab_render.py                              (final, renders.zip)
# Descomprimir renders.zip en render/build/renders/
venv/Scripts/python.exe render/rotulos.py              # salidas/*.png
```

`render/build/` no se versiona. `rotulos.py` necesita el `anclas.json` del mismo armado que se renderizó.

## Qué es real y qué es supuesto

- **Sale del diseño:** geometría y posición de las piezas, pistas, vías, pads y serigrafía de las placas.
- **Recreado a partir de fotos:** etiquetas del SG90 y del BE-180.
- **Supuesto:** marcados de los chips, RFM95W sin blindaje, interior del servo, códigos QR (decorativos), etiqueta y 800 mAh de la batería, colores del PETG.
