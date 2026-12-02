import importlib.util
import time
from bs4 import BeautifulSoup

DEFAULT_PARSER = "lxml" if importlib.util.find_spec("lxml") is not None else "html.parser"


def get_parser_name(parser=None):
    """Retorna o nome do parser efetivo a ser utilizado."""
    return parser or DEFAULT_PARSER


def parse_html(html_text, parser=None, metrics=None, fase="dashboard", etapa=None):
    """Converte texto HTML em BeautifulSoup medindo apenas o tempo de processamento."""
    parser_efetivo = get_parser_name(parser)
    inicio = time.perf_counter()
    soup = BeautifulSoup(html_text, parser_efetivo)
    duracao = time.perf_counter() - inicio
    if metrics is not None:
        metrics.registrar_html(fase=fase, etapa=etapa, duracao_s=duracao)
    return soup
