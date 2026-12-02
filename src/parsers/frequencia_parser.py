import re

from src.core.client import SessaoExpiradaError, _request, eh_sessao_expirada
from src.core.html_parser import parse_html

_HEADERS_AVA = {
    "Referer": "https://sig.cefetmg.br/sigaa/portais/discente/discente.jsf",
    "Origin": "https://sig.cefetmg.br",
    "Content-Type": "application/x-www-form-urlencoded",
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
}


def get_freq(options_params, session, parser=None, metrics=None):
    """Consulta e extrai a carga horária e o total de faltas da disciplina."""
    options = options_params.get("option", [])
    frequencias = options[0] if options else None
    if frequencias is None:
        return {"total_aulas": 0, "faltas": 0}

    onclick_code = frequencias.get("onclick", "")
    match_botao = re.search(r"'(formMenu:j_id_[^']+)'", onclick_code)
    if not match_botao:
        return {"total_aulas": 0, "faltas": 0}
    id_botao_frequencia = match_botao.group(1)

    payload_frequencia = dict(options_params.get("form_inputs", {}))
    payload_frequencia["formMenu"] = "formMenu"
    payload_frequencia[id_botao_frequencia] = id_botao_frequencia
    payload_frequencia["javax.faces.ViewState"] = options_params["view_state"]

    post_url = "https://sig.cefetmg.br/sigaa/ava/index.jsf"
    res_frequencia = _request(
        session,
        "post",
        post_url,
        data=payload_frequencia,
        headers=_HEADERS_AVA,
        metrics=metrics,
        fase="dashboard",
        etapa="frequencia",
    )
    if eh_sessao_expirada(res_frequencia.text, res_frequencia.url):
        raise SessaoExpiradaError("Sessão expirada ao consultar frequência.")

    soup_frequencia = parse_html(
        res_frequencia.text,
        parser=parser,
        metrics=metrics,
        fase="dashboard",
        etapa="frequencia",
    )
    if eh_sessao_expirada(soup_frequencia, res_frequencia.url):
        raise SessaoExpiradaError("Sessão expirada ao consultar frequência.")

    total_aulas = 0
    div_botoes = soup_frequencia.find("div", {"class": "botoes-show"})
    if div_botoes:
        match = re.search(r"CH do Componente:\s*(\d+)", div_botoes.text, re.IGNORECASE)
        if match:
            total_aulas = int(match.group(1))

    num_faltas = 0
    for relacao in soup_frequencia.find_all("table", {"class": "listing"}):
        linhas = relacao.find_all("tr")
        for linha in linhas:
            colunas = linha.find_all("td", recursive=False)
            if len(colunas) >= 2:
                situacao = " ".join(colunas[1].get_text().split()).capitalize()
                if "falta" in situacao.lower():
                    qtd_faltas = re.search(r"\d+", situacao)
                    if qtd_faltas:
                        num_faltas += int(qtd_faltas.group())
                    else:
                        num_faltas += 1

    return {"total_aulas": total_aulas, "faltas": num_faltas}
