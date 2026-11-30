from fastapi.testclient import TestClient
from backend.api.main import app, ADMIN_TOKEN
from backend.ingestor.service import processar_e_persistir
import json
import uuid

client = TestClient(app)

def test_listar_conteudos_e_projetos():
    res_c = client.get("/api/conteudos")
    assert res_c.status_code == 200
    assert len(res_c.json()) > 0

    res_p = client.get("/api/projetos")
    assert res_p.status_code == 200

def test_telemetria_deduplicacao_e_lgpd():
    sessao = f"sess-teste-{uuid.uuid4().hex[:6]}"
    evt_id = f"evt-{uuid.uuid4().hex[:6]}"
    payload = {
        "event_id": evt_id,
        "session_id": sessao,
        "category": "interacao",
        "origin": "app",
        "timestamp": "2026-11-29T21:00:00Z",
        "schema_version": "1.0",
        "payload": {"tela": "projetos"}
    }
    # Primeira inserção deve funcionar
    r1 = client.post("/api/telemetria", json=payload)
    assert r1.status_code == 200

    # Segunda inserção com mesmo event_id deve ser rejeitada (RNF07)
    r2 = client.post("/api/telemetria", json=payload)
    assert r2.status_code == 400

    # Consulta histórico da sessão (RF12)
    hist = client.get(f"/api/sessao/{sessao}")
    assert len(hist.json()) == 1

    # Exclusão LGPD (RN02)
    excluir = client.delete(f"/api/sessao/{sessao}")
    assert excluir.status_code == 200
    assert len(client.get(f"/api/sessao/{sessao}").json()) == 0

def test_presenca_unica_por_evento():
    sessao = f"sess-pres-{uuid.uuid4().hex[:6]}"
    r1 = client.post("/api/presenca", json={
        "session_id": sessao,
        "evento_id": 1,
        "metodo": "qrcode",
        "codigo_qr": "FATEC-DSM-2026"
    })
    assert r1.status_code == 200

    # Segunda presença na mesma sessão deve retornar 409 (RN05)
    r2 = client.post("/api/presenca", json={
        "session_id": sessao,
        "evento_id": 1,
        "metodo": "qrcode",
        "codigo_qr": "FATEC-DSM-2026"
    })
    assert r2.status_code == 409

def test_admin_autenticacao_e_metricas():
    # Sem token retorna 401
    r_unauth = client.post("/api/admin/conteudos", json={"titulo": "T", "secao": "faq", "corpo": "C"})
    assert r_unauth.status_code == 401

    # Com token válido retorna 200
    r_auth = client.post(
        "/api/admin/conteudos",
        headers={"Authorization": f"Bearer {ADMIN_TOKEN}"},
        json={"titulo": "Novo Aviso", "secao": "faq", "corpo": "Inscrições abertas!"}
    )
    assert r_auth.status_code == 200

    # Métricas e exportação
    assert client.get("/api/metricas").status_code == 200
    assert client.get("/api/exportar?formato=csv").status_code == 200