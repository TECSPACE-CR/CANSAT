# Modelos 3D de piezas compradas

| Pieza | Archivo | Origen | Medidas leídas del modelo |
|---|---|---|---|
| Inserto M3 corto | `inserto_M3_corto.step` | GitHub OPRobots/KiCADLibraries, `custom_footprints/3d_models/M3-insert.stp` (GPL-3.0) | Ø4,6 × 3,0 mm |
| Tornillo M3 × 6 cilíndrico (12) | `tornillo_M3x6_cilindrico.step` | Modelo propio (`tornillos.py`), según ISO 4762 | cabeza Ø5,5 × 3 mm, llave de 2,5 mm |
| Servo SG90 | `servo_SG90.step` | Copia de `Documents\Proyectos de SolidWorks\Robotic Arm V1\SERVO` | cuerpo 22,5 × 12,2 mm, 32,1 mm con orejas, 32 mm de alto con palanca y tornillo |
| Batería 802540 | generada en `__init__.py` | Modelo propio: no se encontró un STEP | 8 × 25 × 40 mm nominales |

- En el exoesqueleto (agujeros de Ø4,0: al menos 4,4 mm de fondo, y pasantes los cuatro de la trasera) caben insertos de 3 y de 4 mm de largo. En la torre, los de la trasera están previstos para 3 mm. Medir el que se compre.
- El grosor y el largo de la batería varían según el vendedor: medir la real.
