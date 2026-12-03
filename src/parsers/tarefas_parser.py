import datetime
import logging
import re

from src.core.client import SessaoExpiradaError, _request, eh_sessao_expirada
from src.core.html_parser import parse_html

_RE_ERRO_TAREFAS = re.compile(
    r"comportamento inesperado|ocorreu um erro|erro inesperado",
    re.IGNORECASE,
)
_RE_TAREFAS_VALIDAS = re.compile(r"\bnenhuma tarefa\b", re.IGNORECASE)
_RE_ENVIAR_TAREFA = re.compile(r"^Enviar tarefa$", re.IGNORECASE)
_RE_VER_ENVIO = re.compile(r"^Visualizar Tarefa Enviada/Corrigida$", re.IGNORECASE)
_RE_PERIODO = re.compile(
    r"\b(?:a|até)\s+(\d{2}/\d{2}/\d{4})\s+às\s+(\d{2})[h:](\d{2})\b",
    re.IGNORECASE,
)


def get_tarefas_detalhado(options_params, session, parser=None, metrics=None, agora=None):
    """Consulta as tarefas futuras e retorna (tarefas, houve_erro)."""
    data_atual = agora or datetime.datetime.now()

    tarefas_opt = options_params.get("option_tarefas")
    if "option_tarefas" not in options_params:
        options = options_params.get("option", [])
        tarefas_opt = options[3] if len(options) > 3 else None

    if tarefas_opt is None:
        logging.warning("Tarefas: opção ausente no menu da turma.")
        return {}, True

    onclick_code = tarefas_opt.get("onclick", "") + " " + tarefas_opt.get("href", "")
    match_botao = re.search(r"""['"](formMenu:[^'"]+)['"]""", onclick_code)
    if not match_botao:
        logging.warning("Tarefas: comando do menu não reconhecido.")
        return {}, True
    id_botao_tarefas = match_botao.group(1)

    payload_tarefas = dict(options_params.get("form_inputs", {}))
    payload_tarefas["formMenu"] = "formMenu"
    payload_tarefas[id_botao_tarefas] = id_botao_tarefas
    payload_tarefas["javax.faces.ViewState"] = options_params["view_state"]

    headers = {
        "Referer": options_params["url_atual"],
        "Origin": "https://sig.cefetmg.br",
        "Content-Type": "application/x-www-form-urlencoded",
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
    }

    res_tarefas = _request(
        session,
        "post",
        options_params.get("url_menu") or options_params["url_atual"],
        data=payload_tarefas,
        headers=headers,
        metrics=metrics,
        fase="dashboard",
        etapa="tarefas",
    )
    if eh_sessao_expirada(res_tarefas.text, res_tarefas.url):
        raise SessaoExpiradaError("Sessão expirada ao consultar tarefas.")

    soup_tarefas = parse_html(
        res_tarefas.text,
        parser=parser,
        metrics=metrics,
        fase="dashboard",
        etapa="tarefas",
    )
    if eh_sessao_expirada(soup_tarefas, res_tarefas.url):
        raise SessaoExpiradaError("Sessão expirada ao consultar tarefas.")

    texto_pagina = soup_tarefas.get_text(" ", strip=True)
    if _RE_ERRO_TAREFAS.search(texto_pagina):
        logging.warning("Tarefas: SIGAA devolveu uma página de erro.")
        return {}, True

    tarefas = {}
    tabela_identificada = False
    houve_erro = False
    for tabela in soup_tarefas.find_all("table"):
        coluna_nome = coluna_periodo = None
        descricao_pendente = False
        for linha in tabela.find_all("tr"):
            if linha.find_parent("table") is not tabela:
                continue
            cabecalhos = linha.find_all("th", recursive=False)
            if cabecalhos:
                titulos = [" ".join(th.get_text(" ", strip=True).casefold().split())
                           for th in cabecalhos]
                nome_idx = next((i for i, t in enumerate(titulos) if t in {"título", "tarefa"}), None)
                periodo_idx = next((i for i, t in enumerate(titulos) if t in {"período de entrega", "período"}), None)
                if nome_idx is not None and periodo_idx is not None:
                    coluna_nome, coluna_periodo = nome_idx, periodo_idx
                    tabela_identificada = True
                    continue

            celulas = linha.find_all("td", recursive=False)
            if not celulas:
                continue
            if descricao_pendente and len(celulas) == 1:
                descricao_pendente = False
                continue
            descricao_pendente = any(td.get("rowspan") == "2" for td in celulas)
            duas_acoes = len(celulas) >= 2 and all(
                "icon" in td.get("class", []) for td in celulas[-2:]
            )
            if duas_acoes:
                # No SIGAA, apenas a última célula representa o envio do aluno.
                ver_envio = celulas[-1].find(["img", "a"])
            else:
                ver_envio = linha.find(title=_RE_VER_ENVIO)
            enviar = linha.find(title=_RE_ENVIAR_TAREFA)
            enviada = ver_envio is not None and ver_envio.find_parent("tr") is linha
            if coluna_nome is not None:
                nome_idx, periodo_idx = coluna_nome, coluna_periodo
            elif enviada or (enviar is not None and enviar.find_parent("tr") is linha):
                tabela_identificada = True
                nome_idx, periodo_idx = 1, 2
            else:
                continue

            if len(celulas) <= max(nome_idx, periodo_idx):
                if not _RE_TAREFAS_VALIDAS.search(linha.get_text(" ", strip=True)):
                    houve_erro = True
                continue
            nome = " ".join(celulas[nome_idx].get_text(" ", strip=True).split())
            periodo = " ".join(celulas[periodo_idx].get_text(" ", strip=True).split())
            prazo = _RE_PERIODO.search(periodo)
            if not nome or not prazo:
                houve_erro = True
                continue
            dia, hora, minuto = prazo.groups()
            data = f"{dia} às {hora}h{minuto}"
            try:
                limite = datetime.datetime.strptime(data, "%d/%m/%Y às %Hh%M")
            except ValueError:
                houve_erro = True
                continue
            if data_atual < limite:
                tarefas[nome] = [data, enviada]

    reconhecida = tabela_identificada or _RE_TAREFAS_VALIDAS.search(texto_pagina)
    if not reconhecida:
        logging.warning("Tarefas: a resposta do SIGAA não contém a tabela esperada.")
    return tarefas, houve_erro or not reconhecida


def get_tarefas(options_params, session, parser=None, metrics=None, agora=None):
    """Retorna apenas o dicionário de tarefas futuras para compatibilidade."""
    tarefas, _ = get_tarefas_detalhado(
        options_params,
        session,
        parser=parser,
        metrics=metrics,
        agora=agora,
    )
    return tarefas
