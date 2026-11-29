import pytest
from backend.ingestor.validator import validar_mensagem, ContratoInvalidoError

def test_mensagem_valida_completa():
    msg = {
        "event_id": "evt-001",
        "session_id": "sess-xyz",
        "category": "interacao",
        "origin": "app",
        "timestamp": "2026-11-29T20:00:00Z",
        "schema_version": "1.0",
        "payload": {"tela": "matriz_curricular"}
    }
    resultado = validar_mensagem(msg)
    assert resultado["event_id"] == "evt-001"
    assert resultado["schema_version"] == "1.0"

def test_rejeita_mensagem_sem_versao_esquema():
    msg_incompleta = {
        "event_id": "evt-002",
        "session_id": "sess-xyz",
        "category": "interacao",
        "origin": "app",
        "timestamp": "2026-11-29T20:00:00Z",
        "payload": {"tela": "home"}
    }
    with pytest.raises(ContratoInvalidoError):
        validar_mensagem(msg_incompleta)

def test_rejeita_mensagem_sem_consentimento():
    msg_sem_consentimento = {
        "event_id": "evt-003",
        "session_id": "",
        "category": "sensor",
        "origin": "app",
        "timestamp": "2026-11-29T20:00:00Z",
        "schema_version": "1.0",
        "payload": {}
    }
    with pytest.raises(ContratoInvalidoError):
        validar_mensagem(msg_sem_consentimento)