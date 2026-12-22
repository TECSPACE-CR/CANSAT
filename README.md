# CanSat v2 (TECSPACE)

## Manejo de versiones
- `main`: solo hitos aprobados, con etiqueta (`hito-1-auditoria`, `hito-2-arquitectura`, ...).
- `develop`: integración.
- `feature/<tema>` y `fix/<tema>` salen de `develop` y vuelven con merge commit; luego se borran.
- Commits convencionales en inglés: `tipo(alcance): descripción`.
- Cada placa fabricada lleva su revisión en la serigrafía y una etiqueta `pcb/<placa>/revA`.
- No se versionan copias de las fuentes originales (`auditoria/copias`, `auditoria/repo`).
