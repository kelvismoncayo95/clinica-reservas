# Contexto del Proyecto - Sistema de Reservas Clínica

Este documento explica el propósito del proyecto, las decisiones técnicas y el estado actual, para que cualquier desarrollador que se sume entienda el contexto.

## 1. ¿Qué es este proyecto?
Es un sistema web de gestión de turnos para una clínica médica pequeña. Reemplaza la gestión por WhatsApp y planillas por un sistema centralizado con 4 roles: Admin, Recepción, Médico y Paciente.

## 2. Stack Tecnológico
- **Backend:** FastAPI (Python 3.12), SQLAlchemy 2.x, Alembic, Pydantic v2.
- **Base de datos:** PostgreSQL 15 (con extensión `btree_gist`).
- **Frontend:** HTML, CSS y JavaScript vanilla (sin frameworks).
- **Infraestructura:** Docker, Docker Compose, GitHub Actions (CI).
- **Testing:** Pytest (39 tests de integración contra PostgreSQL real).
- **Deploy:** Backend en Render, Frontend en Vercel, DB en Neon.

## 3. Decisiones Técnicas Clave
- **Evitar solapamientos:** Se usa un `EXCLUDE USING gist` en PostgreSQL. Si dos personas reservan el mismo horario a la vez, la base de datos frena la segunda. El backend lo captura y devuelve un error amigable.
- **Zona Horaria:** Todas las comparaciones de "ahora" y "hoy" usan la hora de la clínica (`ahora_en_la_clinica()` / `hoy_en_la_clinica()` en `time_utils.py`, con `ZoneInfo("America/Montevideo")`), nunca la del servidor. El servidor de producción está en UTC (3 h adelante): con `datetime.now()` a secas, un turno de dentro de una hora se veía como "pasado". Hay tests que lo detectan (`tests/test_time_utils.py`).
- **Migraciones:** La migración del `EXCLUDE` activa `btree_gist` sola, así una base nueva queda lista con `alembic upgrade head`.
- **Tests:** Los tests corren contra una base separada (`clinica_test`). Se crean datos con fixtures y se limpian después.
- **Emails:** Integración con Resend API. En desarrollo, solo envía al email de prueba.
- **Seguridad:** Rate limiting (5/min en login), XSS protection, JWT, gitleaks (sin secretos en el repo).

## 4. Estado Actual
- **Backend:** 48 endpoints funcionando.
- **Frontend:** Login, panel de paciente, panel de admin, panel de médico.
- **Tests:** 39 tests en verde, CI configurado en GitHub Actions.
- **Video:** recorrido de 40 s en `docs/video/`, generado por `scripts/video/grabar.py`.
- **Deploy:** Sistema desplegado y funcionando en internet.
- **Datos:** Base de datos poblada con 50 pacientes, 6 médicos y 100 citas (datos ficticios).

## 5. Metodología de Trabajo
Reglas clave:
- Producción (`main`) siempre debe estar estable: los cambios entran por rama + Pull Request y con el CI en verde.
- Nunca borrar la base de datos de producción.
- Trabajar en ramas `feature/...`.
- Probar en local antes de subir.

## 6. Mejoras futuras (feedback de QA)
1. ~~**Responsive móvil:** Ajustar vistas en celulares.~~ (Resuelto)
2. ~~**Edición/Creación de médicos:** El formulario actual no guarda cambios.~~ (Resuelto)
3. **Verificación de doble correo:** Al registrarse, pedir confirmación por email.
4. ~~**Recuperación de contraseña:** Implementar "Olvidé mi contraseña".~~ (Resuelto)
5. ~~**Fechas en agenda del paciente:** Mejorar legibilidad.~~ (Resuelto)
6. ~~**Horarios en agenda:** Mejorar legibilidad.~~ (Resuelto)
7. ~~**Búsqueda con tildes:** "Lucia" y "Lucía" encuentran lo mismo.~~ (Resuelto, verificado en la prueba de punta a punta del 2026-11-28)
8. **Médicos sin horarios:** al paciente le aparecen en la lista médicos recién creados que todavía no tienen horarios (el calendario queda sin días disponibles). Mejor ocultarlos hasta que tengan agenda.
