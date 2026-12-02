import re

from src.core.client import SessaoExpiradaError, _request, eh_sessao_expirada
from src.core.html_parser import parse_html

_RE_FORM_TURMA = re.compile(r"^form_acessarTurmaVirtual")


def get_nome(html_ou_soup, parser=None, metrics=None, fase="dashboard", etapa="nome_login"):
    """Extrai o nome do estudante a partir do HTML ou soup do portal."""
    if html_ou_soup is None:
        return "Estudante"
    if not isinstance(html_ou_soup, (str, bytes)) and hasattr(html_ou_soup, "find"):
        soup = html_ou_soup
    else:
        soup = parse_html(
            html_ou_soup,
            parser=parser,
            metrics=metrics,
            fase=fase,
            etapa=etapa,
        )
    p = soup.find("p", {"class": "usuario"})
    if not p or not p.span:
        return "Estudante"
    return p.span.text


def carregar_portal_discente(url_discente, session, parser=None, metrics=None):
    """Busca o portal do discente e retorna (materias, nome)."""
    resposta = _request(
        session,
        "get",
        url_discente,
        metrics=metrics,
        fase="dashboard",
        etapa="turmas",
    )
    if eh_sessao_expirada(resposta.text, resposta.url):
        raise SessaoExpiradaError("Sessão expirada ao carregar turmas.")

    soup = parse_html(
        resposta.text,
        parser=parser,
        metrics=metrics,
        fase="dashboard",
        etapa="turmas",
    )
    if eh_sessao_expirada(soup, resposta.url):
        raise SessaoExpiradaError("Sessão expirada ao carregar turmas.")

    materias = soup.find_all("form", {"id": _RE_FORM_TURMA})
    nome = get_nome(soup)
    return (materias if materias else False), nome


def get_materias(url_discente, session, parser=None, metrics=None):
    """Busca a lista de formulários de turmas no portal do discente."""
    materias, _ = carregar_portal_discente(
        url_discente,
        session,
        parser=parser,
        metrics=metrics,
    )
    return materias


def validar_portal_discente(html, url=None, parser=None):
    """Valida critérios estruturais mínimos para verificar se uma resposta representa o portal de turmas."""
    if not html:
        return False, "HTML vazio"
    if not url or "discente.jsf" not in str(url):
        return False, "URL diferente de discente.jsf"

    soup = parse_html(html, parser=parser)
    if eh_sessao_expirada(soup, url):
        return False, "Resposta indica tela de login ou sessão expirada"

    if not soup.find("p", {"class": "usuario"}):
        return False, "Cabeçalho do usuário ausente"

    forms = soup.find_all("form", {"id": _RE_FORM_TURMA})
    if not forms:
        return False, "Nenhum formulário de turma encontrado"

    for form in forms:
        nome_form = form.get("name")
        action = form.get("action")
        link = form.find("a")
        vs = form.find("input", {"name": "javax.faces.ViewState"})
        if not nome_form or not action or not link or not vs or not vs.get("value"):
            return False, "Formulário de turma sem campos ocultos ou ViewState válidos"
        onclick = link.get("onclick", "")
        if not re.search(fr"'({re.escape(nome_form)}:j_id_[^']+)'", onclick):
            return False, "Identificador de botão JSF ausente no formulário"
        if not re.search(r"'frontEndIdTurma':'([^']+)'", onclick):
            return False, "frontEndIdTurma ausente no formulário"

    return True, "Estrutura válida"
