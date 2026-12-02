import requests

from src.core.client import SessaoExpiradaError
import src.parsers.options_parser as options_parser
import src.parsers.notas_parser as notas_parser
import src.parsers.frequencia_parser as frequencia_parser
import src.parsers.tarefas_parser as tarefas_parser


def get_datas_by_materia(materia, url_discente, session, nome, parser=None, metrics=None):
    """Coleta notas, frequência e tarefas de uma turma sem omitir a disciplina em falhas parciais."""
    nome_materia = options_parser.extrair_nome_materia(materia)
    resultado_padrao = {
        "total_aulas": 0,
        "total_faltas": 0,
        "notas_atual": None,
        "tarefas": {},
        "tarefas_erro": True,
    }

    try:
        options_params = options_parser.get_options_params(
            materia,
            url_discente,
            session,
            parser=parser,
            metrics=metrics,
        )
    except SessaoExpiradaError:
        raise
    except requests.RequestException:
        return {nome_materia: resultado_padrao}

    if not options_params:
        return {nome_materia: resultado_padrao}

    nome_final = options_params.get("nome") or nome_materia

    try:
        notas_atual = notas_parser.get_notas(
            options_params,
            session,
            nome,
            parser=parser,
            metrics=metrics,
        )
    except SessaoExpiradaError:
        raise
    except requests.RequestException:
        notas_atual = None

    try:
        freq = frequencia_parser.get_freq(
            options_params,
            session,
            parser=parser,
            metrics=metrics,
        )
        total_aulas = freq["total_aulas"]
        num_faltas = freq["faltas"]
    except SessaoExpiradaError:
        raise
    except requests.RequestException:
        total_aulas = 0
        num_faltas = 0

    try:
        tarefas, tarefas_erro = tarefas_parser.get_tarefas_detalhado(
            options_params,
            session,
            parser=parser,
            metrics=metrics,
        )
    except SessaoExpiradaError:
        raise
    except (requests.RequestException, KeyError, IndexError, AttributeError):
        tarefas = {}
        tarefas_erro = True

    return {
        nome_final: {
            "total_aulas": total_aulas,
            "total_faltas": num_faltas,
            "notas_atual": notas_atual,
            "tarefas": tarefas,
            "tarefas_erro": tarefas_erro,
        }
    }
