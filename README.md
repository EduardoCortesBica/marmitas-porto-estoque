# Sistema de Controle de Estoque e Validade de Alimentos

Projeto acadêmico do curso de Análise e Desenvolvimento de Sistemas para a **Marmitas Porto**. O sistema pretende organizar o estoque e acompanhar a validade dos alimentos, contribuindo para reduzir o desperdício e para o **ODS 12 — Consumo e Produção Responsáveis**.

O gerenciamento de produtos permite cadastrar, consultar, editar e excluir produtos sem histórico de aproveitamento. A página de validade apresenta os produtos por vencimento e identifica os vencidos e os próximos ao vencimento. Unidades antigas permanecem no banco; ao editar um produto com unidade anterior, selecione uma das opções atuais. Autenticação e registro de aproveitamentos serão desenvolvidos posteriormente.

## Tecnologias e organização

- Python 3.12, Flask 3.1 e SQLite com o módulo nativo `sqlite3`.
- Bootstrap 5.3 carregado por CDN, que requer acesso à internet.
- Arquitetura monolítica em três camadas: apresentação (`app/routes.py`, `templates/` e `static/`), negócio (`app/services/`) e dados (`app/data/`).

O banco é criado automaticamente em `instance/estoque.sqlite3` na primeira inicialização. As tabelas são criadas se ainda não existirem; tabelas existentes não são alteradas.

## Execução local no Windows

Instale o Python 3.12 com o instalador oficial e habilite o pip. No PowerShell, dentro da pasta do projeto, execute:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe run.py
```

Acesse http://127.0.0.1:5050. Para encerrar, pressione `Ctrl+C`. Os comandos não exigem ativar o ambiente virtual. O servidor integrado destina-se ao desenvolvimento local.
