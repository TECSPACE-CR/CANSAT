# CanSat v2 (TECSPACE)

Satélite de práctica del tamaño de una lata (66 × 122 mm): mide inclinación, temperatura, presión y posición, transmite por LoRa a 915 MHz y suelta un paracaídas con un servo.

![Vista por partes](mecanica/explosion.png)

> Estado: diseño en revisión. Todavía no se ha fabricado ni volado; los valores de consumo, antena y descenso son calculados.

| Carpeta | Contenido |
|---|---|
| `docs/` | Arquitectura, diagramas de bloques, esquemáticos, liberación del paracaídas y guion para redes |
| `pcb/` | Placas en KiCad: PDS (potencia), OBCC (cerebro y radio), sensores y trasera (conexión entre módulos) |
| `mecanica/` | Exoesqueleto, bahía del paracaídas y ensamble en CadQuery |
| `simulacion/` | Campo de la antena LoRa por el método de momentos |
| `render/` | Escenas de Blender, animación, voz, música y montaje del reel |
| `auditoria/` | Revisión de la versión anterior |

El reel terminado y su kit están en [WEBMASTER / Reel CanSat](https://github.com/TECSPACE-CR/WEBMASTER/tree/main/Reel%20CanSat).

![Ensamble](mecanica/ensamble_exo.png)

## Manejo de versiones
- `main`: solo hitos aprobados, con etiqueta (`hito-1-auditoria`, `hito-2-arquitectura`, ...).
- `develop`: integración.
- `feature/<tema>` y `fix/<tema>` salen de `develop` y vuelven con merge commit; luego se borran.
- Commits convencionales en inglés: `tipo(alcance): descripción`.
- Cada placa fabricada lleva su revisión en la serigrafía y una etiqueta `pcb/<placa>/revA`.
- No se versionan copias de las fuentes originales (`auditoria/copias`, `auditoria/repo`).
