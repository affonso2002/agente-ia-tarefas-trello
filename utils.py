"""Funções auxiliares sem dependência de serviços externos."""

from __future__ import annotations

import unicodedata
from datetime import date, datetime, time, timezone


# Cada status aceita nomes alternativos comuns em quadros do Trello.
STATUS_ALIASES = {
    "a fazer": {"a fazer", "to do", "todo"},
    "em andamento": {"em andamento", "doing", "in progress"},
    "concluido": {"concluido", "concluida", "done", "completed", "complete"},
}


def normalizar_texto(valor: str) -> str:
    """Padroniza texto: remove acentos, ignora maiúsculas e espaços extras."""
    texto = unicodedata.normalize("NFKD", str(valor or ""))
    sem_acentos = "".join(caractere for caractere in texto if not unicodedata.combining(caractere))
    return " ".join(sem_acentos.casefold().split())


def status_canonico(status: str) -> str | None:
    """Retorna o status padronizado ou None quando ele não é reconhecido."""
    status_normalizado = normalizar_texto(status)
    if status_normalizado in {"todas", "todos", "tudo", "all"}:
        return "todas"

    for status_padrao, apelidos in STATUS_ALIASES.items():
        if status_normalizado in apelidos:
            return status_padrao
    return None


def aliases_do_status(status: str) -> set[str]:
    """Retorna todos os nomes aceitos para uma coluna do Trello."""
    status_padrao = status_canonico(status)
    if status_padrao in (None, "todas"):
        raise ValueError(
            "Status inválido. Use 'A fazer', 'Em andamento', 'Concluído' ou 'todas'."
        )
    return STATUS_ALIASES[status_padrao]


def data_para_trello(data_vencimento: str) -> str:
    """Converte YYYY-MM-DD para ISO 8601, usando meio-dia UTC.

    O horário ao meio-dia UTC evita que a data apareça como o dia anterior
    em fusos horários brasileiros que ficam algumas horas atrás do UTC.
    A tarefa continua sendo tratada como uma data, não como um horário marcado.
    """
    try:
        data = date.fromisoformat(str(data_vencimento).strip())
    except (TypeError, ValueError) as erro:
        raise ValueError("A data deve estar no formato AAAA-MM-DD, por exemplo 2026-12-08.") from erro

    vencimento = datetime.combine(data, time(hour=12), tzinfo=timezone.utc)
    return vencimento.isoformat(timespec="seconds").replace("+00:00", "Z")
