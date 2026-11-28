"""La hora "actual" tiene que ser la de la clínica, no la del servidor.

En producción (Render) el servidor está en UTC, 3 horas adelante de Montevideo. Si se compara contra
datetime.now() del servidor, un turno de dentro de una hora parece "pasado" y el paciente no lo puede
reservar. En GitHub Actions el runner también está en UTC, así que estos tests detectan el error.
"""
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from app.core.config import get_settings
from app.services.time_utils import ahora_en_la_clinica, hoy_en_la_clinica, is_past_datetime


def _ahora():
    return datetime.now(ZoneInfo(get_settings().CLINIC_TIMEZONE))


def test_un_turno_dentro_de_una_hora_no_es_pasado():
    en_una_hora = _ahora() + timedelta(hours=1)
    assert not is_past_datetime(en_una_hora.date(), en_una_hora.time().replace(tzinfo=None))


def test_un_turno_de_hace_una_hora_si_es_pasado():
    hace_una_hora = _ahora() - timedelta(hours=1)
    assert is_past_datetime(hace_una_hora.date(), hace_una_hora.time().replace(tzinfo=None))


def test_ahora_y_hoy_son_los_de_la_clinica():
    referencia = _ahora().replace(tzinfo=None)
    assert abs(ahora_en_la_clinica() - referencia) < timedelta(seconds=5)
    assert hoy_en_la_clinica() == referencia.date()
