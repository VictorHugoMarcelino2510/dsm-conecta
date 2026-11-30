import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).resolve().parents[2] / "dsm_conecta.db"

def get_connection():
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_connection()
    cur = conn.cursor()

    # Tabela de Série Temporal (Telemetria) com deduplicação por event_id (RNF07)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS telemetria (
            event_id TEXT PRIMARY KEY,
            session_id TEXT NOT NULL,
            category TEXT NOT NULL,
            origin TEXT NOT NULL,
            timestamp TEXT NOT NULL,
            particao_dia TEXT NOT NULL,
            schema_version TEXT NOT NULL,
            payload_json TEXT NOT NULL,
            ingested_at TEXT NOT NULL
        )
    """)
    cur.execute("""
        CREATE INDEX IF NOT EXISTS idx_telemetria_cat_ts
        ON telemetria (category, timestamp)
    """)

    # Registro de presença única por sessão e evento (RN05)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS presencas (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            session_id TEXT NOT NULL,
            evento_id INTEGER NOT NULL,
            metodo TEXT NOT NULL,
            registrado_em TEXT NOT NULL,
            UNIQUE(session_id, evento_id)
        )
    """)

    # Tabelas Relacionais de Conteúdo Público (Seção 6.4)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS conteudos (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            titulo TEXT NOT NULL,
            secao TEXT NOT NULL,
            corpo TEXT NOT NULL,
            aprovado INTEGER DEFAULT 1
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS projetos (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            titulo TEXT NOT NULL,
            descricao TEXT NOT NULL,
            tecnologias TEXT NOT NULL,
            imagem_url TEXT
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS eventos (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            titulo TEXT NOT NULL,
            local TEXT NOT NULL,
            data_inicio TEXT NOT NULL,
            data_fim TEXT NOT NULL,
            latitude REAL,
            longitude REAL,
            codigo_qr TEXT
        )
    """)

    # Seed inicial caso o banco esteja vazio
    cur.execute("SELECT COUNT(*) FROM conteudos")
    if cur.fetchone()[0] == 0:
        cur.executemany(
            "INSERT INTO conteudos (titulo, secao, corpo, aprovado) VALUES (?, ?, ?, ?)",
            [
                ("Sobre o Curso DSM", "apresentacao", "Tecnólogo em Desenvolvimento de Software Multiplataforma (6 semestres, gratuito, Fatec Zona Sul). Forma profissionais para Web, Mobile, Cloud e Ciência de Dados.", 1),
                ("1º Semestre", "matriz", "Algoritmos e Lógica de Programação, Desenvolvimento Web I, Design Digital, Engenharia de Software I, Sistemas Operacionais e Redes.", 1),
                ("2º Semestre", "matriz", "Banco de Dados Relacional, Estrutura de Dados, Desenvolvimento Web II, Técnicas de Programação I, Engenharia de Software II.", 1),
                ("3º Semestre", "matriz", "Banco de Dados Não Relacional, Desenvolvimento Web III, Técnicas de Programação II, Gestão Ágil de Projetos, Interação Humano Computador.", 1),
                ("4º Semestre", "matriz", "Programação para Dispositivos Móveis I, Integração e Entrega Contínua, Laboratório de Des. Web, Internet das Coisas e Aplicações.", 1),
                ("5º Semestre", "matriz", "Programação para Dispositivos Móveis II, Aprendizagem de Máquina, Computação em Nuvem I, Segurança no Desenvolvimento de Aplicações.", 1),
                ("6º Semestre", "matriz", "Mineração de Dados, Laboratório de Desenvolvimento Multiplataforma, Computação em Nuvem II, Qualidade e Testes de Software.", 1),
            ]
        )
        cur.executemany(
            "INSERT INTO projetos (titulo, descricao, tecnologias, imagem_url) VALUES (?, ?, ?, ?)",
            [
                ("DSM Conecta", "Aplicativo multiplataforma de divulgação do curso com telemetria distribuída em tempo real.", "Python, FastAPI, MQTT, SQLite/TimescaleDB, PWA", ""),
                ("FitTech Mobile", "Aplicativo de acompanhamento de treinos, dietas e hidratação com design responsivo.", "Ionic, Angular, TypeScript", ""),
                ("Ztech Assistente LPN", "Assistente virtual por voz com reconhecimento de fala e automação de tarefas.", "Python, SpeechRecognition, pyttsx3", ""),
            ]
        )
        cur.execute(
            "INSERT INTO eventos (titulo, local, data_inicio, data_fim, latitude, longitude, codigo_qr) VALUES (?, ?, ?, ?, ?, ?, ?)",
            ("Feira de Profissões Fatec Zona Sul", "Fatec Zona Sul - São Paulo/SP", "2026-01-01T08:00:00", "2026-12-31T23:59:59", -23.6695, -46.7214, "FATEC-DSM-2026")
        )

    conn.commit()
    conn.close()

if __name__ == "__main__":
    init_db()
    print(f"Banco inicializado com sucesso em: {DB_PATH}")
    init_db()

if __name__ == "__main__":
    print(f"Banco inicializado com sucesso em: {DB_PATH}")