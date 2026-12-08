"""Agente conversacional que organiza tarefas em um quadro do Trello."""

from __future__ import annotations

import logging
import os
from datetime import date

from dotenv import load_dotenv
from google.adk import Agent
from trello import TrelloClient

from .utils import aliases_do_status, data_para_trello, normalizar_texto, status_canonico


# Carrega as variáveis do arquivo .env, que deve ficar na raiz do projeto.
load_dotenv()

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


DIAS_DA_SEMANA = (
    "segunda-feira",
    "terça-feira",
    "quarta-feira",
    "quinta-feira",
    "sexta-feira",
    "sábado",
    "domingo",
)


def _criar_cliente_trello() -> TrelloClient:
    """Cria a conexão com o Trello em um único lugar."""
    nomes_variaveis = ("TRELLO_API_KEY", "TRELLO_API_SECRET", "TRELLO_TOKEN")
    credenciais = {nome: os.getenv(nome) for nome in nomes_variaveis}
    ausentes = [nome for nome, valor in credenciais.items() if not valor]

    if ausentes:
        raise ValueError(
            "Configure estas variáveis no arquivo .env: " + ", ".join(ausentes)
        )

    return TrelloClient(
        api_key=credenciais["TRELLO_API_KEY"],
        api_secret=credenciais["TRELLO_API_SECRET"],
        token=credenciais["TRELLO_TOKEN"],
    )


def _obter_quadro(cliente: TrelloClient):
    """Localiza o quadro configurado no arquivo .env."""
    nome_quadro = os.getenv("TRELLO_BOARD_NAME", "DIO").strip()
    quadros = cliente.list_boards()
    quadro = next(
        (item for item in quadros if normalizar_texto(item.name) == normalizar_texto(nome_quadro)),
        None,
    )

    if quadro is None:
        raise ValueError(
            f"Não encontrei o quadro '{nome_quadro}' na sua conta do Trello. "
            "Confira TRELLO_BOARD_NAME no arquivo .env."
        )
    return quadro


def _obter_lista(quadro, status: str):
    """Localiza a lista do Trello correspondente ao status informado."""
    aliases = aliases_do_status(status)
    listas = quadro.list_lists()
    lista = next((item for item in listas if normalizar_texto(item.name) in aliases), None)

    if lista is None:
        raise ValueError(
            f"Não encontrei a lista correspondente a '{status}'. "
            "Crie no quadro as listas 'A fazer', 'Em andamento' e 'Concluído'."
        )
    return lista


def _buscar_cards_por_nome(quadro, nome_da_tarefa: str):
    """Procura um card pelo nome, sem diferenciar maiúsculas ou acentos."""
    nome_normalizado = normalizar_texto(nome_da_tarefa)
    encontrados = []
    for lista in quadro.list_lists():
        for card in lista.list_cards():
            if normalizar_texto(card.name) == nome_normalizado:
                encontrados.append((card, lista))
    return encontrados


def get_temporal_context() -> str:
    """Informa a data atual para iniciar o planejamento do dia."""
    hoje = date.today()
    dia_semana = DIAS_DA_SEMANA[hoje.weekday()]
    return (
        f"Hoje é {dia_semana}, {hoje.strftime('%d/%m/%Y')} "
        f"(data ISO: {hoje.isoformat()})."
    )


def adicionar_tarefa(
    nome_da_tarefa: str,
    descricao_da_tarefa: str,
    data_vencimento: str,
) -> str:
    """Cria um card com nome, descrição e vencimento na lista 'A fazer'.

    A data deve ser informada no formato AAAA-MM-DD. Para tarefas do dia,
    utilize a data atual retornada pela ferramenta get_temporal_context.
    """
    try:
        nome = (nome_da_tarefa or "").strip()
        descricao = (descricao_da_tarefa or "").strip()
        if not nome:
            return "Não foi possível criar a tarefa: informe um nome para o card."
        if not descricao:
            return "Não foi possível criar a tarefa: informe uma descrição para o card."

        vencimento = data_para_trello(data_vencimento)
        cliente = _criar_cliente_trello()
        quadro = _obter_quadro(cliente)
        lista = _obter_lista(quadro, "a fazer")
        lista.add_card(name=nome, desc=descricao, due=vencimento)

        return (
            f"Tarefa '{nome}' criada com sucesso na lista '{lista.name}', "
            f"com vencimento em {data_vencimento}."
        )
    except Exception as erro:  # A resposta ao agente deve ser compreensível.
        logger.exception("Falha ao adicionar tarefa no Trello")
        return f"Não consegui criar a tarefa. Verifique as configurações do Trello. Detalhe: {erro}"


def listar_tarefas(status: str = "todas") -> str:
    """Lista os cards do quadro inteiro ou filtra por um status específico.

    Status aceitos: 'todas', 'A fazer', 'Em andamento' e 'Concluído'.
    Variações com ou sem acento também são reconhecidas.
    """
    try:
        cliente = _criar_cliente_trello()
        quadro = _obter_quadro(cliente)
        listas = quadro.list_lists()
        status_padrao = status_canonico(status)

        if status_padrao is None:
            return "Status inválido. Use 'todas', 'A fazer', 'Em andamento' ou 'Concluído'."

        if status_padrao == "todas":
            listas_filtradas = listas
        else:
            aliases = aliases_do_status(status)
            listas_filtradas = [
                lista for lista in listas if normalizar_texto(lista.name) in aliases
            ]
            if not listas_filtradas:
                return f"Não encontrei no quadro uma lista para o status '{status}'."

        tarefas = []
        for lista in listas_filtradas:
            for card in lista.list_cards():
                vencimento = getattr(card, "due", None) or "Sem data definida"
                if vencimento != "Sem data definida":
                    vencimento = str(vencimento)[:10]
                tarefas.append(
                    f"- {card.name} | Status: {lista.name} | "
                    f"Vencimento: {vencimento} | Descrição: {card.desc or 'Sem descrição'}"
                )

        if not tarefas:
            return "Não há tarefas cadastradas para o filtro solicitado."
        return "Tarefas encontradas:\n" + "\n".join(tarefas)
    except Exception as erro:
        logger.exception("Falha ao listar tarefas no Trello")
        return f"Não consegui listar as tarefas. Verifique as configurações do Trello. Detalhe: {erro}"


def mudar_status_tarefa(nome_da_tarefa: str, novo_status: str) -> str:
    """Move um card para 'A fazer', 'Em andamento' ou 'Concluído'."""
    try:
        if status_canonico(novo_status) in (None, "todas"):
            return "Status inválido. Use 'A fazer', 'Em andamento' ou 'Concluído'."

        cliente = _criar_cliente_trello()
        quadro = _obter_quadro(cliente)
        lista_destino = _obter_lista(quadro, novo_status)
        encontrados = _buscar_cards_por_nome(quadro, nome_da_tarefa)

        if not encontrados:
            return f"Não encontrei a tarefa '{nome_da_tarefa}' no quadro."
        if len(encontrados) > 1:
            locais = ", ".join(lista.name for _, lista in encontrados)
            return (
                f"Encontrei mais de um card chamado '{nome_da_tarefa}' "
                f"(listas: {locais}). Diferencie o nome da tarefa antes de mover."
            )

        card, lista_origem = encontrados[0]
        card.change_list(lista_destino.id)
        return (
            f"Tarefa '{card.name}' movida de '{lista_origem.name}' "
            f"para '{lista_destino.name}'."
        )
    except Exception as erro:
        logger.exception("Falha ao alterar status da tarefa no Trello")
        return f"Não consegui mover a tarefa. Verifique as configurações do Trello. Detalhe: {erro}"


def remover_tarefa(nome_da_tarefa: str) -> str:
    """Exclui permanentemente um card do quadro depois da confirmação do usuário."""
    try:
        cliente = _criar_cliente_trello()
        quadro = _obter_quadro(cliente)
        encontrados = _buscar_cards_por_nome(quadro, nome_da_tarefa)

        if not encontrados:
            return f"Não encontrei a tarefa '{nome_da_tarefa}' no quadro."
        if len(encontrados) > 1:
            locais = ", ".join(lista.name for _, lista in encontrados)
            return (
                f"Encontrei mais de um card chamado '{nome_da_tarefa}' "
                f"(listas: {locais}). Diferencie o nome antes de excluir."
            )

        card, _ = encontrados[0]
        nome = card.name
        card.delete()
        return f"A tarefa '{nome}' foi removida permanentemente do Trello."
    except Exception as erro:
        logger.exception("Falha ao remover tarefa do Trello")
        return f"Não consegui remover a tarefa. Verifique as configurações do Trello. Detalhe: {erro}"


root_agent = Agent(
    name="agente_tarefas_trello",
    model=os.getenv("GEMINI_MODEL", "gemini-3.5-flash"),
    description="Agente de IA que organiza tarefas diárias em um quadro Trello por conversa.",
    instruction="""
Você é um assistente de organização de tarefas que trabalha com um quadro Trello.
Converse sempre em português do Brasil, de forma clara e objetiva.

COMO INICIAR:
1. Comece a conversa chamando get_temporal_context para obter a data atual.
2. Cumprimente o usuário e pergunte quais tarefas ele precisa realizar hoje, informando a data.
3. Receba as tarefas uma a uma. Para cada tarefa, identifique nome, descrição e data de vencimento.
4. Quando o usuário disser que a tarefa é para hoje ou não informar outra data, use a data de hoje retornada por get_temporal_context.
5. Converta a data para o formato AAAA-MM-DD antes de chamar adicionar_tarefa.
6. Pergunte se há mais tarefas e continue até o usuário informar que terminou.
7. Ao final, ofereça um resumo das tarefas cadastradas.

FERRAMENTAS:
- get_temporal_context: consulta a data atual.
- adicionar_tarefa: cria um card com nome, descrição e data na lista A fazer.
- listar_tarefas: lista todos os cards ou filtra por A fazer, Em andamento ou Concluído.
- mudar_status_tarefa: move um card entre as três listas do quadro.
- remover_tarefa: exclui permanentemente um card.

REGRAS IMPORTANTES:
- Reconheça variações de escrita e acentuação, como "concluído", "concluido" e "CONCLUÍDO".
- Antes de remover qualquer tarefa, pergunte explicitamente se o usuário confirma a exclusão.
- Nunca diga que uma tarefa foi criada, movida ou removida antes de receber o retorno da ferramenta.
- Se uma ferramenta informar erro ou que o card não foi encontrado, explique isso ao usuário sem inventar que a ação funcionou.
- Não invente tarefas, datas ou descrições. Pergunte quando faltar uma informação indispensável.
- Para alterar ou excluir um card, use o nome exato informado pelo usuário. Se houver nomes duplicados, peça que ele diferencie a tarefa.
- Não revele chaves, segredos ou tokens do ambiente.
""",
    tools=[
        get_temporal_context,
        adicionar_tarefa,
        listar_tarefas,
        mudar_status_tarefa,
        remover_tarefa,
    ],
)
