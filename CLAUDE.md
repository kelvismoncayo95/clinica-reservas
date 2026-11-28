# CLAUDE.md

Guía para cualquier sesión de IA (o persona) que trabaje en este repositorio. Es un solo archivo y se
actualiza cuando aprendemos algo nuevo sobre el proyecto. Se trabaja y se responde en español.

## Qué es

Sistema de turnos para una clínica pequeña (admin, recepción, médico y paciente), con demo pública.
"Terminado" significa que la demo funciona sin errores, los tests pasan y el repositorio se ve profesional.

## Reglas del proyecto

- `main` es producción: los cambios entran por rama + Pull Request, con el CI en verde.
- Deploy: Render (backend) y Vercel (frontend) publican desde `main`. Render corre `alembic upgrade head`
  antes de arrancar; si una migración falla, el deploy no se publica y queda la versión anterior.
- Nunca borrar la base de datos de producción.
- Antes de subir: correr los tests (`cd backend && pytest -q`, contra la base `clinica_test`) y, si se tocó el
  frontend, probarlo en el navegador.
- **Hora:** para "ahora" y "hoy" usar siempre `ahora_en_la_clinica()` / `hoy_en_la_clinica()`
  (`app/services/time_utils.py`), nunca `datetime.now()` ni `date.today()`: el servidor de producción está en UTC.
- **Tests con fechas:** no depender de la hora a la que corren (ver `horario_a_menos_de_24h` en
  `tests/test_appointments.py`). El CI corre en UTC y a cualquier hora.
- Correos: Resend en modo prueba (remitente `onboarding@resend.dev`), solo llegan al dueño de la cuenta.
- Los usuarios de la demo usan emails `.test` (ej. `maria.admin@clinicadelsur.test`): no usar validaciones que
  rechacen ese dominio (por ejemplo `EmailStr` de Pydantic en datos que vuelven en las respuestas).
- No subir secretos (claves, contraseñas) ni documentos privados: los de trabajo personal están en `.gitignore`.

## Mapa rápido

- `backend/app/api/` → endpoints.
- `backend/app/services/` → lógica de negocio (`time_utils.py`: horas y franjas).
- `backend/app/models/` → tablas (SQLAlchemy). `backend/app/schemas/` → validación (Pydantic).
- `backend/alembic/` → migraciones (la del `EXCLUDE` activa `btree_gist`).
- `backend/tests/` → tests con Pytest (base `clinica_test`).
- `frontend/` → HTML, CSS y JS sin frameworks.
- `scripts/video/` → genera el video del recorrido (`docs/video/`).
- `docs/` → PRD, TRD, contexto, plan y capturas.
