from datetime import datetime

class ContratoInvalidoError(Exception):
    """Exceção lançada quando a mensagem não atende ao contrato JSON do DSM Conecta."""
    pass

CAMPOS_OBRIGATORIOS = [
    "event_id",
    "session_id",
    "category",
    "origin",
    "timestamp",
    "schema_version",
    "payload",
]

VERSOES_SUPORTADAS = {"1.0"}

def validar_mensagem(mensagem: dict) -> dict:
    if not isinstance(mensagem, dict):
        raise ContratoInvalidoError("A mensagem deve ser um objeto JSON válido.")

    for campo in CAMPOS_OBRIGATORIOS:
        if campo not in mensagem or mensagem[campo] is None:
            raise ContratoInvalidoError(f"Campo obrigatório ausente: {campo}")

    # Regra de Negócio RN01 / RNF15: sessão anônima obrigatória (consentimento dado)
    if not str(mensagem["session_id"]).strip():
        raise ContratoInvalidoError("Identificador de sessão inválido ou sem consentimento.")

    if not str(mensagem["event_id"]).strip():
        raise ContratoInvalidoError("Identificador de evento inválido.")

    # Openness (Seção 6.3): verificação explícita da versão do esquema
    if str(mensagem["schema_version"]) not in VERSOES_SUPORTADAS:
        raise ContratoInvalidoError(f"Versão de esquema não suportada: {mensagem['schema_version']}")

    if not isinstance(mensagem["payload"], dict):
        raise ContratoInvalidoError("O campo payload deve ser um dicionário JSON.")

    # Validação de timestamp ISO 8601
    try:
        datetime.fromisoformat(str(mensagem["timestamp"]).replace("Z", "+00:00"))
    except ValueError:
        raise ContratoInvalidoError("Timestamp fora do padrão ISO 8601.")

    return mensagem