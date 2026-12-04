# 🎓 SIGAA Flow — CEFET-MG

O **SIGAA Flow** é uma aplicação web em Python (Flask + Jinja2, HTML, CSS e JavaScript) que reúne informações acadêmicas do período atual: notas, frequência, tarefas e saldo do Restaurante Universitário (RU), apresentado em quantidade de vezes disponíveis (não em reais).

## O que o app mostra

- Carga horária e nota acumulada de cada disciplina;
- faltas registradas e estimativa de faltas restantes com base no limite de 25%;
- tarefas futuras e seu status de envio (com sinalização quando há falha ao ler tarefas);
- saldo do RU em quantidade de vezes disponíveis; se o portal não apresentar o valor, o painel informa que está indisponível;
- busca por disciplina, filtros rápidos (`Todas`, `Com pendências`, `Atenção em faltas`, `Sem nota`), alternância entre **Cartões** e **Tabela**, atualização sob demanda e modo claro/escuro persistido no navegador.

O app acessa o portal do SIGAA por requisições HTTP e interpreta as páginas com BeautifulSoup e `lxml`. Foi desenvolvido para a instância do CEFET-MG (`sig.cefetmg.br`); outras instituições podem usar estruturas HTML diferentes.

## Padrões de página esperados

Para que a extração funcione, as páginas do SIGAA precisam apresentar uma estrutura semelhante às imagens abaixo.

### Notas e resultado da disciplina

A página deve mostrar a tabela de alunos matriculados, incluindo o nome do estudante e as colunas de notas e resultado.

![Padrão esperado para a página de notas do SIGAA](assets/images/padrao_notas.png)

### Frequência

A página deve apresentar a tabela de frequência com as colunas **Data** e **Situação**, listando as aulas e as presenças ou faltas registradas.

![Padrão esperado para a página de frequência do SIGAA](assets/images/padrao_frequencia.png)

## Requisitos e execução local

É necessário Python 3.12+ compatível com as dependências listadas em `requirements.txt`.

```bash
pip install -r requirements.txt
python app.py
```

Acesse `http://127.0.0.1:5000` no navegador. Opcionalmente, defina `PORT` ou `SECRET_KEY` via variáveis de ambiente (ou arquivo `.env`).

## Login, sessão e privacidade

Entre com as credenciais do SIGAA. A sessão autenticada (`requests.Session`) e as credenciais ativas são mantidas apenas em memória no servidor durante a sessão do usuário, associadas a um identificador opaco no cookie HTTP, e não são gravadas em arquivo ou banco de dados pelo projeto. Use **Sair** na navegação para encerrar a sessão e fechar a conexão HTTP associada.

> **Atenção:** o cliente HTTP atualmente desativa a validação de certificados SSL (`session.verify = False`) por causa de problemas de certificado reportados pelo portal. Isso reduz a segurança da conexão; evite usar o app em redes não confiáveis e habilite a validação SSL assim que a causa puder ser corrigida.

## Estrutura do projeto

```text
├── app.py                     # Ponto de entrada Flask e configuração da aplicação
├── templates/                 # Templates HTML (Jinja2) e componentes reutilizáveis
├── static/
│   ├── css/styles.css         # Estilos responsivos e temas claro/escuro
│   └── js/app.js              # Interatividade de tema, filtros, modal e carregamento
├── src/
│   ├── core/                  # Cliente HTTP, parser HTML, métricas e modelos
│   ├── parsers/               # Leitura das páginas HTML do SIGAA
│   ├── services/              # Orquestração de consultas e cálculo de apresentação
│   └── web/                   # Rotas Flask e gerenciamento de sessões em memória
├── assets/images/             # Imagens de referência do guia
└── requirements.txt           # Dependências Python
```

## Limitações

- A extração depende da estrutura das páginas do SIGAA e pode precisar de ajustes quando o portal mudar.
- São exibidas apenas informações publicadas e disponíveis para a conta autenticada no momento da consulta.
- As sessões ficam em memória no servidor e são encerradas ao reiniciar a aplicação ou após expiração por inatividade.
