import os
import csv
import io
import json
import uuid
import asyncio
from datetime import datetime, timezone, timedelta
from typing import Optional
from fastapi import FastAPI, HTTPException, Header, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from dotenv import load_dotenv

from backend.ingestor.database import get_connection, init_db
from backend.ingestor.service import processar_e_persistir

load_dotenv()
ADMIN_TOKEN = os.getenv("JWT_SECRET", "chave_super_secreta_fatec_2026")

app = FastAPI(
    title="DSM Conecta API",
    description="API Multiplataforma e Motor de Análise em Tempo Real - Fatec Zona Sul",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.on_event("startup")
def startup():
    init_db()

# --- MODELOS PYDANTIC ---
class TelemetriaIn(BaseModel):
    event_id: Optional[str] = None
    session_id: str
    category: str
    origin: str = "app"
    timestamp: Optional[str] = None
    schema_version: str = "1.0"
    payload: dict = {}

class PresencaIn(BaseModel):
    session_id: str
    evento_id: int
    metodo: str  # "qrcode" ou "geolocalizacao"
    codigo_qr: Optional[str] = None
    latitude: Optional[float] = None
    longitude: Optional[float] = None

class ConteudoIn(BaseModel):
    titulo: str
    secao: str
    corpo: str

# --- ENDPOINTS PÚBLICOS (RF01 a RF06) ---
@app.get("/api/conteudos")
def listar_conteudos(secao: Optional[str] = None):
    conn = get_connection()
    if secao:
        rows = conn.execute("SELECT * FROM conteudos WHERE aprovado = 1 AND secao = ?", (secao,)).fetchall()
    else:
        rows = conn.execute("SELECT * FROM conteudos WHERE aprovado = 1").fetchall()
    conn.close()
    return [dict(r) for r in rows]

@app.get("/api/projetos")
def listar_projetos():
    conn = get_connection()
    rows = conn.execute("SELECT * FROM projetos").fetchall()
    conn.close()
    return [dict(r) for r in rows]

@app.get("/api/eventos")
def listar_eventos():
    conn = get_connection()
    rows = conn.execute("SELECT * FROM eventos").fetchall()
    conn.close()
    return [dict(r) for r in rows]

# --- TELEMETRIA VIA HTTP FALLBACK E PRESENÇA (RF10, RF11, RF13, RNF11) ---
@app.post("/api/telemetria")
def receber_telemetria(evento: TelemetriaIn):
    dados = evento.model_dump()
    if not dados["event_id"]:
        dados["event_id"] = str(uuid.uuid4())
    if not dados["timestamp"]:
        dados["timestamp"] = datetime.now(timezone.utc).isoformat()
    ok = processar_e_persistir(json.dumps(dados))
    if not ok:
        raise HTTPException(status_code=400, detail="Mensagem inválida, sem consentimento ou duplicada.")
    return {"status": "registrado", "event_id": dados["event_id"]}

@app.post("/api/presenca")
def registrar_presenca(dados: PresencaIn):
    if not dados.session_id.strip():
        raise HTTPException(status_code=403, detail="Consentimento LGPD obrigatório (RN01).")
    conn = get_connection()
    evento = conn.execute("SELECT * FROM eventos WHERE id = ?", (dados.evento_id,)).fetchone()
    if not evento:
        conn.close()
        raise HTTPException(status_code=404, detail="Evento não encontrado.")

    if dados.metodo == "qrcode" and dados.codigo_qr != evento["codigo_qr"]:
        conn.close()
        raise HTTPException(status_code=400, detail="Código QR inválido para este evento.")

    try:
        conn.execute(
            "INSERT INTO presencas (session_id, evento_id, metodo, registrado_em) VALUES (?, ?, ?, ?)",
            (dados.session_id, dados.evento_id, dados.metodo, datetime.now(timezone.utc).isoformat()),
        )
        conn.commit()
    except Exception:
        conn.close()
        raise HTTPException(status_code=409, detail="Presença já registrada para esta sessão neste evento (RN05).")
    conn.close()
    return {"status": "presenca_confirmada", "evento": evento["titulo"]}

# --- LGPD: HISTÓRICO E EXCLUSÃO DA SESSÃO (RF12, RN02) ---
@app.get("/api/sessao/{session_id}")
def historico_sessao(session_id: str):
    conn = get_connection()
    rows = conn.execute(
        "SELECT event_id, category, timestamp, payload_json FROM telemetria WHERE session_id = ? ORDER BY timestamp DESC",
        (session_id,),
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]

@app.delete("/api/sessao/{session_id}")
def excluir_sessao(session_id: str):
    conn = get_connection()
    conn.execute("DELETE FROM telemetria WHERE session_id = ?", (session_id,))
    conn.execute("DELETE FROM presencas WHERE session_id = ?", (session_id,))
    conn.commit()
    conn.close()
    return {"status": "dados_excluidos_lgpd"}

# --- MOTOR DE ANÁLISE EM TEMPO REAL (RF19 a RF25) ---
def calcular_metricas(janela_minutos: int = 60):
    conn = get_connection()
    limite = (datetime.now(timezone.utc) - timedelta(minutes=janela_minutos)).isoformat()

    total_eventos = conn.execute("SELECT COUNT(*) FROM telemetria").fetchone()[0]
    sessoes_ativas = conn.execute(
        "SELECT COUNT(DISTINCT session_id) FROM telemetria WHERE timestamp >= ?", (limite,)
    ).fetchone()[0]
    total_presencas = conn.execute("SELECT COUNT(*) FROM presencas").fetchone()[0]

    por_categoria = conn.execute(
        "SELECT category, COUNT(*) as total FROM telemetria WHERE timestamp >= ? GROUP BY category ORDER BY total DESC",
        (limite,),
    ).fetchall()

    # Detecção simples de anomalia estatística (RF22): pico > 20 eventos na janela
    eventos_janela = sum(r["total"] for r in por_categoria)
    alerta_anomalia = eventos_janela > 20

    conn.close()
    return {
        "janela_minutos": janela_minutos,
        "total_eventos_historico": total_eventos,
        "visitantes_ativos_janela": sessoes_ativas,
        "total_presencas": total_presencas,
        "eventos_na_janela": eventos_janela,
        "media_movel_por_minuto": round(eventos_janela / max(janela_minutos, 1), 2),
        "alerta_anomalia": alerta_anomalia,
        "ranking_categorias": [dict(r) for r in por_categoria],
        "atualizado_em": datetime.now(timezone.utc).isoformat(),
    }

@app.get("/api/metricas")
def obter_metricas(janela: int = 60):
    return calcular_metricas(janela)

@app.get("/api/exportar")
def exportar_dados_abertos(formato: str = "json"):
    conn = get_connection()
    # RN08: dados abertos somente agregados e anonimizados
    rows = conn.execute(
        "SELECT particao_dia as data, category as categoria, origin as origem, COUNT(*) as total_eventos FROM telemetria GROUP BY particao_dia, category, origin"
    ).fetchall()
    conn.close()
    dados = [dict(r) for r in rows]

    if formato == "csv":
        output = io.StringIO()
        writer = csv.DictWriter(output, fieldnames=["data", "categoria", "origem", "total_eventos"])
        writer.writeheader()
        writer.writerows(dados)
        output.seek(0)
        return StreamingResponse(
            iter([output.getvalue()]),
            media_type="text/csv",
            headers={"Content-Disposition": "attachment; filename=dsm_conecta_dados_abertos.csv"},
        )
    return dados

# --- PAINEL ADMINISTRATIVO AUTENTICADO (RF23, RNF12) ---
@app.post("/api/admin/conteudos")
def criar_conteudo(item: ConteudoIn, authorization: Optional[str] = Header(None)):
    if authorization != f"Bearer {ADMIN_TOKEN}":
        raise HTTPException(status_code=401, detail="Token administrativo inválido ou ausente.")
    conn = get_connection()
    conn.execute(
        "INSERT INTO conteudos (titulo, secao, corpo, aprovado) VALUES (?, ?, ?, 1)",
        (item.titulo, item.secao, item.corpo),
    )
    conn.commit()
    conn.close()
    return {"status": "conteudo_publicado"}

# --- CANAL EM TEMPO REAL WEBSOCKET (RNF05) ---
@app.websocket("/ws/tempo-real")
async def websocket_tempo_real(websocket: WebSocket):
    await websocket.accept()
    try:
        while True:
            await websocket.send_json(calcular_metricas(60))
            await asyncio.sleep(2)  # Atualiza a cada 2s (abaixo do limite de 3s da RNF05)
    except WebSocketDisconnect:
        pass
@app.get("/")
def servir_frontend():
    return FileResponse("frontend/index.html")