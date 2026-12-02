import datetime

_HOJE = datetime.datetime.now()
_FUTURO_1 = (_HOJE + datetime.timedelta(days=10)).strftime("%d/%m/%Y às 23h59")
_FUTURO_2 = (_HOJE + datetime.timedelta(days=20)).strftime("%d/%m/%Y às 18h00")
_PASSADO_1 = (_HOJE - datetime.timedelta(days=15)).strftime("%d/%m/%Y às 23h59")

ESTUDANTE_NOME = "ALUNO EXEMPLO ANONIMO"

TURMAS_SPEC = [
    {
        "id": "TURMA_HASH_001",
        "form_id": "form_acessarTurmaVirtual",
        "btn_id": "form_acessarTurmaVirtual:j_id_jsp_1001_1",
        "view_state": "j_id2",
        "nome": "ALGORITMOS E ESTRUTURAS DE DADOS II",
    },
    {
        "id": "TURMA_HASH_002",
        "form_id": "form_acessarTurmaVirtual_1",
        "btn_id": "form_acessarTurmaVirtual_1:j_id_jsp_1001_2",
        "view_state": "j_id2",
        "nome": "CALCULO DIFERENCIAL E INTEGRAL II",
    },
    {
        "id": "TURMA_HASH_003",
        "form_id": "form_acessarTurmaVirtual_2",
        "btn_id": "form_acessarTurmaVirtual_2:j_id_jsp_1001_3",
        "view_state": "j_id2",
        "nome": "ARQUITETURA DE COMPUTADORES",
    },
    {
        "id": "TURMA_HASH_004",
        "form_id": "form_acessarTurmaVirtual_3",
        "btn_id": "form_acessarTurmaVirtual_3:j_id_jsp_1001_4",
        "view_state": "j_id2",
        "nome": "BANCO DE DADOS",
    },
    {
        "id": "TURMA_HASH_005",
        "form_id": "form_acessarTurmaVirtual_4",
        "btn_id": "form_acessarTurmaVirtual_4:j_id_jsp_1001_5",
        "view_state": "j_id2",
        "nome": "ENGENHARIA DE SOFTWARE",
    },
]

_SCRIPTS_E_CABECALHO = """
<!DOCTYPE html>
<html lang="pt-BR">
<head>
<meta charset="utf-8"/>
<title>SIGAA - Sistema Integrado de Gestão de Atividades Acadêmicas</title>
<script type="text/javascript">
function prevenirDuploClique() { return true; }
function jsfcljs(form, params, target) { return false; }
</script>
</head>
<body>
<div id="container">
  <div id="cabecalho">
    <div id="info-sistema"><span>CEFET-MG - SIGAA</span></div>
    <div id="painel-usuario">
      <p class="usuario"><span>""" + ESTUDANTE_NOME + """</span></p>
    </div>
  </div>
"""

_RODAPE = """
  <div id="rodape"><p>SIGAA | Diretoria de Tecnologia da Informação</p></div>
</div>
</body>
</html>
"""

HTML_LOGIN_PAGE = """<!DOCTYPE html>
<html lang="pt-BR">
<head><meta charset="utf-8"/><title>SIGAA - Login</title></head>
<body>
<div id="conteudo">
  <form name="loginForm" method="post" action="/sigaa/logar.do?dispatch=logOn">
    <input type="text" name="user.login" value=""/>
    <input type="password" name="user.senha" value=""/>
    <input type="submit" value="Entrar"/>
  </form>
</div>
</body>
</html>
"""

HTML_LOGIN_INVALIDO = """<!DOCTYPE html>
<html lang="pt-BR">
<head><meta charset="utf-8"/><title>SIGAA - Login</title></head>
<body>
<div id="conteudo">
  <center>Usuário e/ou senha inválidos</center>
  <form name="loginForm" method="post" action="/sigaa/logar.do?dispatch=logOn">
    <input type="text" name="user.login" value=""/>
    <input type="password" name="user.senha" value=""/>
    <input type="submit" value="Entrar"/>
  </form>
</div>
</body>
</html>
"""

HTML_SESSAO_EXPIRADA = """<!DOCTYPE html>
<html lang="pt-BR">
<head><meta charset="utf-8"/><title>SIGAA - Sessão Expirada</title></head>
<body>
<div id="conteudo">
  <p class="erro">Sua sessão expirou. Por favor, efetue o login novamente.</p>
  <form name="loginForm" method="post" action="/sigaa/logar.do?dispatch=logOn">
    <input type="text" name="user.login" value=""/>
    <input type="password" name="user.senha" value=""/>
  </form>
</div>
</body>
</html>
"""


def _montar_form_turma(spec):
    return (
        f'<form action="/sigaa/portais/discente/discente.jsf" '
        f'enctype="application/x-www-form-urlencoded" id="{spec["form_id"]}" '
        f'method="post" name="{spec["form_id"]}">'
        f'<input name="{spec["form_id"]}" type="hidden" value="{spec["form_id"]}"/>'
        f'<a href="#" onclick="var a=function(){{return prevenirDuploClique();}};'
        f'var b=function(){{if(typeof jsfcljs == \'function\'){{'
        f'jsfcljs(document.getElementById(\'{spec["form_id"]}\'),'
        f'{{\'{spec["btn_id"]}\':\'{spec["btn_id"]}\','
        f'\'frontEndIdTurma\':\'{spec["id"]}\'}},'
        f'\'\');}}return false}};return (a()==false) ? false : b();">'
        f'{spec["nome"]}</a>'
        f'<input id="javax.faces.ViewState" name="javax.faces.ViewState" '
        f'type="hidden" value="{spec["view_state"]}"/>'
        f'</form>'
    )


_AVISOS_PORTAL = "".join(
    f'<li class="noticia-item">Aviso acadêmico #{i} — Calendário e orientações do semestre.</li>'
    for i in range(1, 35)
)

HTML_PORTAL_DISCENTE = (
    _SCRIPTS_E_CABECALHO
    + '<div id="portal-docente-discente">'
    + f'<ul class="noticias">{_AVISOS_PORTAL}</ul>'
    + '<table class="turmas-portal">'
    + "".join(f"<tr><td>{_montar_form_turma(s)}</td></tr>" for s in TURMAS_SPEC)
    + "</table></div>"
    + _RODAPE
)

HTML_PORTAL_INCOMPLETO = (
    _SCRIPTS_E_CABECALHO
    + '<div id="portal-discente-resumo"><p>Página inicial sem listagem completa</p>'
    + _montar_form_turma(TURMAS_SPEC[0])
    + "</div>"
    + _RODAPE
)


def _montar_ava_menu(turma_idx, view_state="j_id5", incluir_tarefas=True):
    base = "formMenu:j_id_jsp_311393315"
    painel_3_links = (
        f'<a href="#" onclick="jsfcljs(document.getElementById(\'formMenu\'),{{\'{base}_80\':\'{base}_80\'}},\'\');return false;">Enquetes</a>'
        f'<a href="#" onclick="jsfcljs(document.getElementById(\'formMenu\'),{{\'{base}_81\':\'{base}_81\'}},\'\');return false;">Questionários</a>'
    )
    if incluir_tarefas:
        painel_3_links += (
            f'<a href="#" onclick="jsfcljs(document.getElementById(\'formMenu\'),{{\'{base}_82\':\'{base}_82\'}},\'\');return false;">Tarefas</a>'
        )
    hidden_inputs = "".join(
        f'<input type="hidden" name="formMenu:hidden_{k}" value="v{k}"/>'
        for k in range(1, 18)
    )
    return (
        _SCRIPTS_E_CABECALHO
        + '<form id="formMenu" name="formMenu" method="post" action="/sigaa/ava/index.jsf">'
        + '<input type="hidden" name="formMenu" value="formMenu"/>'
        + f'<input type="hidden" name="{base}_69" value="ativo_{turma_idx}"/>'
        + hidden_inputs
        + f'<input type="hidden" id="javax.faces.ViewState" name="javax.faces.ViewState" value="{view_state}"/>'
        + '<table class="rich-panelbar"><tr><td class="rich-panelbar-content">'
        + f'<a href="#" onclick="jsfcljs(document.getElementById(\'formMenu\'),{{\'{base}_10\':\'{base}_10\'}},\'\');return false;">Principal</a>'
        + '</td></tr><tr><td class="rich-panelbar-content">'
        + f'<a href="#" onclick="jsfcljs(document.getElementById(\'formMenu\'),{{\'{base}_20\':\'{base}_20\'}},\'\');return false;">Frequência</a>'
        + f'<a href="#" onclick="jsfcljs(document.getElementById(\'formMenu\'),{{\'{base}_21\':\'{base}_21\'}},\'\');return false;">Participantes</a>'
        + f'<a href="#" onclick="jsfcljs(document.getElementById(\'formMenu\'),{{\'{base}_22\':\'{base}_22\'}},\'\');return false;">Ver Notas</a>'
        + '</td></tr><tr><td class="rich-panelbar-content">'
        + f'<a href="#" onclick="jsfcljs(document.getElementById(\'formMenu\'),{{\'{base}_30\':\'{base}_30\'}},\'\');return false;">Materiais</a>'
        + '</td></tr><tr><td class="rich-panelbar-content">'
        + painel_3_links
        + '</td></tr></table>'
        + '</form>'
        + '<div class="conteudo-principal">'
        + "".join(f"<p>Tópico de aula {k}: conteúdo programático e referências.</p>" for k in range(1, 25))
        + "</div>"
        + _RODAPE
    )


def _montar_pagina_notas(notas_estudante, incluir_tabela=True):
    if not incluir_tabela:
        return (
            _SCRIPTS_E_CABECALHO
            + '<div class="descricaoOperacao"><p>Notas ainda não divulgadas pelo docente.</p></div>'
            + _RODAPE
        )
    linhas = []
    for idx in range(1, 45):
        linhas.append(
            f"<tr><td>202400{idx:03d}</td><td>ESTUDANTE ANONIMO {idx:02d}</td>"
            f"<td>18,0</td><td>21,5</td><td>15,0</td>"
            f"<td>54,5</td><td>-</td><td>54,5</td><td>2</td><td>MATRICULADO</td></tr>"
        )
    n1, n2, n3 = notas_estudante
    linhas.insert(
        22,
        f"<tr><td>202400999</td><td>  {ESTUDANTE_NOME}  </td>"
        f"<td>{n1}</td><td>{n2}</td><td>{n3}</td>"
        f"<td>70,0</td><td>-</td><td>70,0</td><td>4</td><td>MATRICULADO</td></tr>",
    )
    return (
        _SCRIPTS_E_CABECALHO
        + '<table class="tabelaRelatorio">'
        + "<thead><tr><th>Matrícula</th><th>Nome</th><th>U1</th><th>U2</th><th>U3</th>"
        + "<th>Parcial</th><th>Rec</th><th>Final</th><th>Faltas</th><th>Situação</th></tr></thead>"
        + "<tbody>"
        + "".join(linhas)
        + "</tbody></table>"
        + _RODAPE
    )


def _montar_pagina_frequencia(ch_total, ocorrencias_faltas):
    linhas = []
    for dia in range(1, 31):
        situacao = ocorrencias_faltas.get(dia, "Presente")
        linhas.append(f"<tr><td>{dia:02d}/10/2026</td><td>{situacao}</td></tr>")
    return (
        _SCRIPTS_E_CABECALHO
        + f'<div class="botoes-show"><span>CH do Componente: {ch_total}</span></div>'
        + '<table class="listing">'
        + "<thead><tr><th>Data</th><th>Situação</th></tr></thead>"
        + "<tbody>"
        + "".join(linhas)
        + "</tbody></table>"
        + _RODAPE
    )


def _montar_pagina_tarefas(itens):
    linhas = []
    for item in itens:
        icone_enviada = (
            '<a href="#" title="Visualizar Tarefa Enviada/Corrigida">Ver</a>'
            if item["enviada"]
            else ""
        )
        linhas.append(
            f"<tr>"
            f"<td>{item['id']}</td>"
            f"<td><strong>{item['nome']}</strong></td>"
            f"<td>01/10/2026 às 08h00 a {item['prazo']}</td>"
            f"<td><a href=\"#\" title=\"Enviar tarefa\">Enviar</a> {icone_enviada}</td>"
            f"</tr>"
        )
    return (
        _SCRIPTS_E_CABECALHO
        + '<form id="formMenu" name="formMenu" method="post" action="/sigaa/ava/index.jsf">'
        + '<input type="hidden" name="javax.faces.ViewState" value="j_id8"/>'
        + "</form>"
        + '<table class="listing">'
        + "<thead><tr><th>#</th><th>Tarefa</th><th>Período</th><th>Ações</th></tr></thead>"
        + "<tbody>"
        + "".join(linhas)
        + "</tbody></table>"
        + _RODAPE
    )


HTML_TAREFAS_ERRO_INESPERADO = (
    _SCRIPTS_E_CABECALHO
    + '<div id="mensagem-erro"><h3>Comportamento Inesperado!</h3>'
    + "<p>Ocorreu um erro ao processar a solicitação de tarefas no SIGAA.</p></div>"
    + _RODAPE
)

HTML_SALDO_RU_VALIDO = (
    _SCRIPTS_E_CABECALHO
    + '<table class="visualizacao"><tbody>'
    + "<tr><td>Vínculo</td><td>Discente Graduação</td></tr>"
    + "<tr><td>Situação</td><td>Ativo</td></tr>"
    + "<tr><td>Saldo de Refeições</td><td>14 refeições</td></tr>"
    + "</tbody></table>"
    + _RODAPE
)

HTML_SALDO_RU_INDISPONIVEL = (
    _SCRIPTS_E_CABECALHO
    + '<div class="aviso">Cartão do Restaurante Universitário não localizado.</div>'
    + _RODAPE
)

AVA_PAGES_POR_TURMA = {
    "TURMA_HASH_001": {
        "menu": _montar_ava_menu(1, view_state="j_id11", incluir_tarefas=True),
        "notas": _montar_pagina_notas(("22,5", "19,0", "16,5"), incluir_tabela=True),
        "frequencia": _montar_pagina_frequencia(60, {3: "2 Falta(s)", 9: "Falta", 14: "2 Falta(s)"}),
        "tarefas": _montar_pagina_tarefas(
            [
                {"id": 1, "nome": "Lista de Árvores Balanceadas", "prazo": _FUTURO_1, "enviada": True},
                {"id": 2, "nome": "Trabalho Prático Grafos", "prazo": _FUTURO_2, "enviada": False},
                {"id": 3, "nome": "Exercício Diagnóstico", "prazo": _PASSADO_1, "enviada": True},
            ]
        ),
    },
    "TURMA_HASH_002": {
        "menu": _montar_ava_menu(2, view_state="j_id12", incluir_tarefas=True),
        "notas": _montar_pagina_notas(("25,0", "20,0", ""), incluir_tabela=True),
        "frequencia": _montar_pagina_frequencia(90, {5: "2 Falta(s)"}),
        "tarefas": _montar_pagina_tarefas(
            [
                {"id": 1, "nome": "Lista Antiga Integrais", "prazo": _PASSADO_1, "enviada": False},
            ]
        ),
    },
    "TURMA_HASH_003": {
        "menu": _montar_ava_menu(3, view_state="j_id13", incluir_tarefas=True),
        "notas": _montar_pagina_notas(("", "", ""), incluir_tabela=False),
        "frequencia": _montar_pagina_frequencia(60, {}),
        "tarefas": _montar_pagina_tarefas([]),
    },
    "TURMA_HASH_004": {
        "menu": _montar_ava_menu(4, view_state="j_id14", incluir_tarefas=True),
        "notas": _montar_pagina_notas(("30,0", "28,5", "10,0"), incluir_tabela=True),
        "frequencia": _montar_pagina_frequencia(60, {2: "Falta"}),
        "tarefas": HTML_TAREFAS_ERRO_INESPERADO,
    },
    "TURMA_HASH_005": {
        "menu": _SCRIPTS_E_CABECALHO + '<div class="erro-ava">Menu da turma indisponível</div>' + _RODAPE,
        "notas": "",
        "frequencia": "",
        "tarefas": "",
    },
}
