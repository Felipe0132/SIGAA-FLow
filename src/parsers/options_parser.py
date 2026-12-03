import re
from urllib.parse import urljoin

from src.core.client import SessaoExpiradaError, _request, eh_sessao_expirada
from src.core.html_parser import parse_html


def extrair_nome_materia(materia):
    """Extrai o nome legível da disciplina a partir do formulário da turma."""
    if materia is None:
        return "Disciplina"
    link_a = materia.find("a")
    if link_a and link_a.text:
        nome = " ".join(link_a.text.split())
        if nome:
            return nome
    return "Disciplina"


def get_options_params(materia, url_discente, session, parser=None, metrics=None):
    """Abre a turma virtual e extrai os links de menu, inputs ocultos e ViewState."""
    nome_form = materia.get("name")
    link_a = materia.find("a")
    if not nome_form or not link_a:
        return None

    nome_materia = link_a.text.strip()
    onclick_code = link_a.get("onclick", "")

    match_botao = re.search(fr"'({re.escape(nome_form)}:j_id_[^']+)'", onclick_code)
    match_turma = re.search(r"'frontEndIdTurma':'([^']+)'", onclick_code)
    input_vs = materia.find("input", {"name": "javax.faces.ViewState"})
    if not match_botao or not match_turma or not input_vs or not input_vs.get("value"):
        return None

    id_botao = match_botao.group(1)
    id_turma = match_turma.group(1)
    view_state = input_vs["value"]

    payload_materia = {
        nome_form: nome_form,
        id_botao: id_botao,
        "frontEndIdTurma": id_turma,
        "javax.faces.ViewState": view_state,
    }

    res_materia = _request(
        session,
        "post",
        url_discente,
        data=payload_materia,
        metrics=metrics,
        fase="dashboard",
        etapa="turma_abrir",
    )
    if eh_sessao_expirada(res_materia.text, res_materia.url):
        raise SessaoExpiradaError("Sessão expirada ao acessar turma virtual.")

    soup = parse_html(
        res_materia.text,
        parser=parser,
        metrics=metrics,
        fase="dashboard",
        etapa="turma_abrir",
    )
    if eh_sessao_expirada(soup, res_materia.url):
        raise SessaoExpiradaError("Sessão expirada ao acessar turma virtual.")

    url_ava = res_materia.url

    form_menu = soup.find("form", id="formMenu")
    if not form_menu:
        return None

    # O jsfcljs no browser submete o form inteiro, nao so o botao clicado.
    # Por isso, capturamos todos os <input> do formMenu aqui,
    # para que os parsers consigam replicar exatamente o que o browser envia.
    form_inputs = {}
    for inp in form_menu.find_all("input"):
        name = inp.get("name")
        value = inp.get("value", "")
        if name:
            form_inputs[name] = value

    view_state_notas = form_inputs.get("javax.faces.ViewState", "")

    # O JavaScript do RichFaces altera o form antes de enviar (Python nao roda JS, entao forjamos isso):
    # 1. Ele apaga o valor do _69 (tracker do painel ativo).
    # 2. Ele cria dinamicamente o _92 (vazio), que nem existe no HTML original.
    for key in list(form_inputs.keys()):
        m = re.match(r"(formMenu:j_id_jsp_\d+)_69$", key)
        if m:
            base = m.group(1)
            form_inputs[key] = ""
            form_inputs[f"{base}_92"] = ""
            break

    paineis = soup.find_all("td", {"class": "rich-panelbar-content"})
    options_nota_freq = paineis[1].find_all("a") if len(paineis) > 1 else []
    options_tarefas = next(
        (link for link in soup.find_all("a")
         if link.get_text(" ", strip=True).casefold() == "tarefas"
         and "formMenu:" in (link.get("onclick", "") + link.get("href", ""))),
        None,
    )

    if len(options_nota_freq) >= 3:
        options = options_nota_freq + [options_tarefas]
    else:
        options = list(options_nota_freq) + [None] * (3 - len(options_nota_freq)) + [options_tarefas]

    return {
        "url_atual": url_ava,
        "url_menu": urljoin(url_ava, form_menu.get("action") or url_ava),
        "view_state": view_state_notas,
        "form_inputs": form_inputs,
        "option": options,
        "option_tarefas": options_tarefas,
        "nome": nome_materia,
    }
