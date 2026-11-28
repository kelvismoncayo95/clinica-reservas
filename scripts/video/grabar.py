"""Graba el video del recorrido de la clínica: dos pacientes y la recepción, los tres a la vez.

Muestra lo más importante del sistema: cuando un paciente reserva un horario, ese horario aparece ocupado para
cualquier otro (la base de datos no deja que se pisen dos citas), y cuando lo cancela se libera al instante.

Requisitos: la API en http://localhost:8000 con los datos de demo (`python -m scripts.seed_demo_data`) y el
frontend servido en otro puerto, por ejemplo `python -m http.server 5600` dentro de `frontend/` (ese origen tiene
que estar en CORS_ORIGINS). Se corre con el Python de Windows (usa Edge):
    python scripts/video/grabar.py C:\\ruta\\salida --front http://localhost:5600
"""
import argparse
import random
import json
import os
import sys
import time
import urllib.error

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from motor import Grabadora, http_json  # noqa: E402

CLAVE_STAFF = "clinicadelsur2026"   # contraseñas de los datos de demo (públicas en el README)
CLAVE_PACIENTE = "paciente123"
MARCA = {
    "nombre": "Clínica",
    "subtitulo": "Reservas médicas sin turnos superpuestos · demo con datos inventados",
    "fuente": "Segoe UI",
    "colores": {"fondo": "#F3F7F6", "acento": "#0F766E", "texto": "#10211F", "suave": "#4B5F5C", "marco": "#1F2937"},
    "final": ["Python · FastAPI · PostgreSQL · JWT · Docker", "Restricción EXCLUDE de PostgreSQL contra citas superpuestas",
              "github.com/kelvismoncayo95/clinica-reservas"],
    "paso_portada": None,
}


def main() -> int:
    a = argparse.ArgumentParser()
    a.add_argument("salida")
    a.add_argument("--api", default="http://localhost:8000/api/v1")
    a.add_argument("--front", default="http://localhost:5600")
    args = a.parse_args()

    def sesion(email: str, clave: str) -> tuple[str, dict]:
        # El login tiene límite de intentos por minuto (protección contra fuerza bruta): si salta, se espera.
        for _ in range(8):
            try:
                t = http_json(f"{args.api}/auth/login", "POST", formulario={"username": email, "password": clave})["access_token"]
                return t, http_json(f"{args.api}/auth/me", token=t)
            except urllib.error.HTTPError as e:
                if e.code != 429:
                    raise
                time.sleep(15)
        raise RuntimeError("El login sigue limitado: esperá un minuto y probá de nuevo")

    def guardar(token: str, yo: dict) -> str:
        return (f"localStorage.setItem('clinica_token', {json.dumps(token)});"
                f"localStorage.setItem('clinica_user', {json.dumps(json.dumps(yo))});")

    recep = sesion("sofia.recepcion@clinicadelsur.test", CLAVE_STAFF)
    pacientes = http_json(f"{args.api}/patients?limit=50", token=recep[0])
    p1 = random.choice(pacientes)   # otro paciente en cada grabación: su historial queda limpio
    p2 = random.choice([p for p in pacientes if p["last_name"] != p1["last_name"] and p["first_name"] != p1["first_name"]])
    n1, n2 = p1["first_name"], p2["first_name"]
    MARCA["paso_portada"] = f"Para {n2}, ese horario ya figura ocupado"
    s1, s2 = sesion(p1["email"], CLAVE_PACIENTE), sesion(p2["email"], CLAVE_PACIENTE)

    # Citas futuras de grabaciones anteriores: se cancelan para no chocar con el límite de citas por paciente.
    hoy = time.strftime("%Y-%m-%d")
    for token, _ in (s1, s2):
        for c in http_json(f"{args.api}/appointments/me", token=token):
            if c["status"] == "confirmed" and c["appointment_date"] >= hoy:
                http_json(f"{args.api}/appointments/{c['id']}/cancel", "PATCH", token=token)

    g = Grabadora(args.salida)
    try:
        t1 = g.telefono(f"Paciente: {n1}", f"{args.front}/patient.html", guardar(*s1))
        t2 = g.telefono(f"Paciente: {n2}", f"{args.front}/patient.html", guardar(*s2))
        rc = g.telefono("Recepción", f"{args.front}/admin.html", guardar(*recep))
        for s in (t1, t2, rc):
            g.esperar(s, "document.readyState === 'complete'", 60, "cargar las pantallas", grabar=False)
        g.mostrar("Dos pacientes y la recepción, cada uno en su pantalla", 3.5)

        # 1) El primer paciente reserva.
        g.js(t1, "document.getElementById('nav-reservar').click()")
        g.esperar(t1, "document.getElementById('reserva-especialidad').options.length > 1", 30, "cargar especialidades")
        g.mostrar(f"{n1} reserva una cita", 1.5)
        g.js(t1, "__elegir('#reserva-especialidad', 1)")
        g.esperar(t1, "!document.getElementById('reserva-medico').disabled", 20, "cargar médicos")
        g.mostrar(f"{n1} reserva una cita", 1)
        g.js(t1, "__elegir('#reserva-medico', 1)")
        g.esperar(t1, "!!document.querySelector('#section-reservar .calendario-dia-disponible')", 30, "días disponibles")
        g.js(t1, "document.querySelector('#section-reservar .calendario-dia-disponible').scrollIntoView({block: 'center'})")
        g.mostrar("El calendario solo marca los días en que el médico atiende", 2.5)
        g.js(t1, "document.querySelector('#section-reservar .calendario-dia-disponible').click()")
        g.esperar(t1, "!!document.querySelector('.horario-btn:not([disabled])')", 30, "cargar horarios")
        g.js(t1, "document.querySelector('.horario-btn').scrollIntoView({block: 'center'})")
        g.mostrar("Y los horarios libres, agrupados en mañana y tarde", 2)
        hora = g.js(t1, "(() => { const b = document.querySelector('.horario-btn:not([disabled])'); b.click(); return b.textContent.trim(); })()")
        fecha = g.js(t1, "document.getElementById('reserva-fecha').value")
        g.js(t1, "document.getElementById('reserva-submit').scrollIntoView({block: 'center'})")
        g.mostrar(f"Elige las {hora} y confirma", 1.5)
        g.js(t1, "document.getElementById('reserva-submit').click()")
        g.esperar(t1, "!document.getElementById('section-mis-citas').hidden", 30, "confirmar la reserva")
        g.mostrar("La cita queda en «Mis citas»", 2.5)

        # 2) El segundo paciente intenta el mismo horario.
        dia = int(fecha[8:10])
        g.js(t2, "document.getElementById('nav-reservar').click()")
        g.esperar(t2, "document.getElementById('reserva-especialidad').options.length > 1", 30, "especialidades (2)")
        g.js(t2, "__elegir('#reserva-especialidad', 1)")
        g.esperar(t2, "!document.getElementById('reserva-medico').disabled", 20, "médicos (2)")
        g.js(t2, "__elegir('#reserva-medico', 1)")
        elegir_dia = (f"(() => {{ const b = [...document.querySelectorAll('#section-reservar .calendario-dia')]"
                      f".find(x => x.textContent.trim() === '{dia}' && x.classList.contains('calendario-dia-disponible'));"
                      f" if (!b) return false; b.scrollIntoView({{block: 'center'}}); b.click(); return true; }})()")
        g.esperar(t2, elegir_dia, 30, "elegir el mismo día")
        boton_hora = f"[...document.querySelectorAll('.horario-btn')].find(b => b.textContent.trim() === '{hora}')"
        g.esperar(t2, f"!!{boton_hora}", 30, "horarios (2)")
        g.js(t2, f"{boton_hora}.scrollIntoView({{block: 'center'}})")
        ocupado = g.js(t2, f"{boton_hora}.disabled")
        if not ocupado:
            raise RuntimeError("El horario reservado no aparece ocupado para el segundo paciente")
        g.mostrar(MARCA["paso_portada"], 4.5)

        # 3) La recepción lo ve en la agenda.
        g.js(rc, "document.getElementById('nav-citas').click()")
        g.js(rc, f"(() => {{ const f = document.getElementById('filtro-fecha'); f.value = '{fecha}';"
                 " f.dispatchEvent(new Event('input', {bubbles: true})); f.dispatchEvent(new Event('change', {bubbles: true})); })()")
        g.esperar(rc, f"document.getElementById('section-citas')?.textContent.includes('{p1['last_name']}')", 30, "ver la cita en recepción")
        g.mostrar("La recepción la ve en las citas de ese día", 3.5)

        # 4) El primero cancela y el horario se libera.
        menu = (f"[...document.querySelectorAll('.lista-menu')].find(m => [...m.querySelectorAll('button')]"
                f".some(b => b.textContent.trim() === 'Cancelar cita') && m.closest('article')?.textContent.includes('{hora}'))")
        g.js(t1, f"(() => {{ const m = {menu}; m.scrollIntoView({{block: 'center'}}); m.previousElementSibling.click(); }})()")
        g.mostrar(f"{n1} cancela su cita", 1.2)
        g.js(t1, f"__tocar('Cancelar cita', {menu})")
        g.esperar(t1, "document.getElementById('modal-confirm')?.open === true", 15, "abrir la confirmación")
        g.mostrar(f"{n1} cancela su cita", 1.5)
        g.js(t1, "document.getElementById('modal-confirm-aceptar').click()")
        g.mostrar(f"{n1} cancela su cita", 2)
        g.esperar(t2, elegir_dia, 15, "volver a cargar el día")
        g.esperar(t2, f"{boton_hora} && !{boton_hora}.disabled", 30, "que se libere el horario")
        g.js(t2, f"{boton_hora}.scrollIntoView({{block: 'center'}})")
        g.mostrar(f"El horario se libera y {n2} lo puede tomar", 2)
        g.js(t2, f"{boton_hora}.click()")
        g.js(t2, "document.getElementById('reserva-submit').scrollIntoView({block: 'center'})")
        g.mostrar(f"El horario se libera y {n2} lo puede tomar", 1.2)
        g.js(t2, "document.getElementById('reserva-submit').click()")
        g.esperar(t2, "!document.getElementById('section-mis-citas').hidden", 30, "segunda reserva")
        g.mostrar(f"El horario se libera y {n2} lo puede tomar", 2)
        g.js(rc, "(() => { const f = document.getElementById('filtro-fecha'); f.dispatchEvent(new Event('change', {bubbles: true})); })()")
        g.esperar(rc, f"document.getElementById('section-citas')?.textContent.includes('{p2['last_name']}')", 30, "ver el cambio en recepción")
        g.mostrar("Y la recepción ve el cambio al instante", 4)

        g.armar(MARCA)
        return 0
    finally:
        g.cerrar()


if __name__ == "__main__":
    sys.exit(main())
