import datetime
import re

from src.core.client import SessaoExpiradaError, _request, eh_sessao_expirada
from src.core.html_parser import parse_html

_RE_ERRO_TAREFAS = re.compile(
    r"comportamento inesperado|ocorreu um erro|erro inesperado",
    re.IGNORECASE,
)
_RE_TAREFAS_VALIDAS = re.compile(r"nenhuma tarefa|tarefas?", re.IGNORECASE)
_RE_ENVIAR_TAREFA = re.compile(r"^Enviar tarefa$", re.IGNORECASE)
_RE_PERIODO = re.compile(
    r"\ba\s+(\d{2}/\d{2}/\d{4}\s+às\s+\d{2}h\d{2})",
    re.IGNORECASE,
)


def get_tarefas_detalhado(options_params, session, parser=None, metrics=None, agora=None):
    """Consulta as tarefas futuras e retorna (tarefas, houve_erro)."""
    data_atual = agora or datetime.datetime.now()

    tarefas_opt = options_params.get("option_tarefas")
    if tarefas_opt is None:
        options = options_params.get("option", [])
        tarefas_opt = options[3] if len(options) > 3 else None

    if tarefas_opt is None:
        return {}, True

    onclick_code = tarefas_opt.get("onclick", "")
    match_botao = re.search(r"'(formMenu:j_id_[^']+)'", onclick_code)
    if not match_botao:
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
        options_params["url_atual"],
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
        return {}, True

    tarefas_disp_childs = soup_tarefas.find_all("a", {"title": _RE_ENVIAR_TAREFA})
    if not tarefas_disp_childs:
        tem_estrutura_ava = bool(
            soup_tarefas.find("form", id="formMenu")
            or soup_tarefas.find("table", {"class": "listing"})
            or _RE_TAREFAS_VALIDAS.search(texto_pagina)
        )
        if not tem_estrutura_ava:
            return {}, True

    tarefas = {}
    for tarefas_disp_child in tarefas_disp_childs:
        tr_tarefas = tarefas_disp_child.find_parent("tr")
        if not tr_tarefas:
            continue

        td_tarefas = tr_tarefas.find_all("td", recursive=False)
        if len(td_tarefas) >= 3:
            td_nome = td_tarefas[1]
            td_data = td_tarefas[2]
            if not td_nome or not td_data:
                continue

            tarefa_nome = " ".join(td_nome.get_text(" ", strip=True).split())
            texto_periodo = " ".join(td_data.get_text(" ", strip=True).split())
            match_data = _RE_PERIODO.search(texto_periodo)
            if not match_data:
                continue
            tarefa_data = " ".join(match_data.group(1).split())

            tarefa_enviada = bool(
                tr_tarefas.find("a", {"title": "Visualizar Tarefa Enviada/Corrigida"})
            )

            try:
                data_formatada = datetime.datetime.strptime(tarefa_data, "%d/%m/%Y às %Hh%M")
            except ValueError:
                continue
            if data_atual < data_formatada:
                tarefas[tarefa_nome] = [tarefa_data, tarefa_enviada]

    return tarefas, False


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
