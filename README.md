# DSM Conecta — Fatec Zona Sul

Aplicativo multiplataforma de divulgação do curso Superior de Tecnologia em Desenvolvimento de Software Multiplataforma (DSM) integrado a uma arquitetura distribuída de coleta e análise de dados em tempo real.

# DSM Conecta — Fatec Zona Sul

**Desenvolvido por:** Victor Hugo Brito Marcelino (RA: 1371392412014) e Gabriel Oliveira Sousa
**Curso:** Tecnologia em Desenvolvimento de Software Multiplataforma — Fatec Zona Sul  
**Disciplina:** Laboratório de Desenvolvimento de Software Multiplataforma   
**Docente:** Prof. Dr. Winston Aparecido Andrade

## Arquitetura em Camadas
1. **Borda:** Aplicação Web/Mobile/Desktop (PWA) e Nó Sensor Simulado (`backend/simulator/simulador.py`).
2. **Transporte:** Broker MQTT (`backend/ingestor/broker.py` / Eclipse Mosquitto).
3. **Processamento:** Ingestor assíncrono com validação de esquema e deduplicação (`backend/ingestor/service.py`) + API FastAPI com WebSocket (`backend/api/main.py`).
4. **Persistência:** Banco relacional e série temporal particionada por dia (`backend/ingestor/database.py`).

## Como Executar Localmente
1. Ative o ambiente virtual: `.\.venv\Scripts\Activate.ps1`
2. Inicie o Broker MQTT: `python backend/ingestor/broker.py`
3. Inicie o Ingestor: `python -m backend.ingestor.service`
4. Inicie a API e o App: `uvicorn backend.api.main:app --port 8000`
5. Acesse `http://127.0.0.1:8000/` (App e Painéis) ou `http://127.0.0.1:8000/docs` (OpenAPI 3).

## Testes Automatizados (TDD)
Execute `pytest --cov=backend` para validar a cobertura acima de 70%.