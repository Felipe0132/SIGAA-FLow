import re

from src.core.client import SessaoExpiradaError, _request, eh_sessao_expirada
from src.core.html_parser import parse_html


def get_saldo(url_saldo, session, parser=None, metrics=None):
    """Consulta e extrai o saldo do Restaurante Universitário."""
    resposta = _request(
        session,
        "get",
        url_saldo,
        metrics=metrics,
        fase="dashboard",
        etapa="saldo_ru",
    )
    if eh_sessao_expirada(resposta.text, resposta.url):
        raise SessaoExpiradaError("Sessão expirada ao consultar saldo do RU.")

    soup = parse_html(
        resposta.text,
        parser=parser,
        metrics=metrics,
        fase="dashboard",
        etapa="saldo_ru",
    )
    if eh_sessao_expirada(soup, resposta.url):
        raise SessaoExpiradaError("Sessão expirada ao consultar saldo do RU.")

    tabela = soup.find("tbody")
    if not tabela:
        return None

    dados = tabela.find_all("tr")
    if len(dados) < 3:
        return None

    colunas = dados[2].find_all("td")
    if len(colunas) < 2:
        return None

    match = re.search(r"-?\d+", colunas[1].text)
    return match.group() if match else None
