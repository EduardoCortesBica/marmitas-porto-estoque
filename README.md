# Sistema de Controle de Estoque e Validade de Alimentos

Projeto acadêmico do curso de Análise e Desenvolvimento de Sistemas para a **Marmitas Porto**. O sistema pretende organizar o estoque e acompanhar a validade dos alimentos, contribuindo para reduzir o desperdício e para o **ODS 12 — Consumo e Produção Responsáveis**.

O gerenciamento de produtos permite cadastrar, consultar e editar produtos. Produtos com histórico de aproveitamento não podem ser excluídos nem ter nome ou unidade alterados; sua quantidade e data de validade continuam editáveis. A página de validade apresenta os produtos por vencimento, permite registrar o aproveitamento de alimentos dentro da validade e mostra o histórico. Cada registro desconta a quantidade do estoque. Unidades antigas permanecem no banco; ao editar um produto sem histórico que tenha unidade anterior, selecione uma das opções atuais. O acesso ao estoque exige autenticação.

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
.\.venv\Scripts\python.exe criar_usuario.py
.\.venv\Scripts\python.exe run.py
```

Acesse http://127.0.0.1:5050. Para encerrar, pressione `Ctrl+C`. Os comandos não exigem ativar o ambiente virtual. O servidor integrado destina-se ao desenvolvimento local.

Ao criar o usuário, informe o nome e digite a senha duas vezes no terminal; ela não será exibida. A senha deve ter pelo menos 12 caracteres e é guardada como hash scrypt com salt. Não há cadastro público. Para criar outro usuário, execute novamente o comando.

O sistema gera uma chave aleatória em `instance/secret.key` para uso local. Proteja esse arquivo e o banco em `instance/`; ambos são ignorados pelo Git. A sessão expira após uma hora e o botão Sair a invalida. Após cinco tentativas incorretas em 15 minutos, o endereço de origem fica bloqueado por 15 minutos.

## HTTPS para implantação remota

Para configurar HTTPS, defina `MARMITAS_HTTPS=1` e `MARMITAS_SECRET_KEY` com uma chave aleatória persistente de pelo menos 32 caracteres, guardada fora do repositório. Neste modo o cookie exige HTTPS e requisições HTTP são recusadas. O servidor local pode usar os caminhos `MARMITAS_CERTIFICADO` e `MARMITAS_CHAVE_TLS` para um certificado e sua chave privada; ele continua restrito ao endereço local.

Para uma implantação remota real, use um servidor de produção com HTTPS e certificado válido; o servidor integrado do Flask não é apropriado para produção. Quando houver proxy reverso, configure o servidor para reconhecer HTTPS e o endereço real do cliente apenas a partir de proxies confiáveis. O limite de tentativas é por endereço de origem, de modo que usuários atrás do mesmo proxy podem compartilhar o bloqueio.

## Publicação no PythonAnywhere gratuito

O procedimento abaixo prepara uma aplicação WSGI na conta **Eduardo64212**. Ele deve ser realizado manualmente após os arquivos do projeto estarem disponíveis no PythonAnywhere. A conta gratuita oferece uma aplicação web e tem limites de recursos e prazo de expiração; confira a [documentação do plano gratuito](https://help.pythonanywhere.com/pages/FreeAccountsFeatures).

1. Envie os arquivos do projeto para `/home/Eduardo64212/marmitas-porto-estoque` usando Files, ou clone o repositório depois de publicá-lo. Não envie `.venv/`, `instance/`, senhas ou chaves. Como o banco não está no repositório, a instalação remota começa com um banco vazio.
2. Abra um console Bash no PythonAnywhere e execute:

```bash
cd /home/Eduardo64212/marmitas-porto-estoque
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
umask 077
.venv/bin/python criar_usuario.py
chmod 700 instance
chmod 600 instance/secret.key
```

   Informe um novo nome de usuário e uma senha de pelo menos 12 caracteres. O comando cria o banco persistente `instance/estoque.sqlite3` e, se ainda não existir, `instance/secret.key`. Não substitua a chave nem o banco em atualizações posteriores. Para transferir dados existentes, faça backup e migre o banco separadamente por um meio seguro.
3. Na aba **Web**, escolha **Add a new web app**, **Manual configuration** e Python **3.12**. Na seção **Virtualenv**, informe `/home/Eduardo64212/marmitas-porto-estoque/.venv`. Consulte as [instruções oficiais para Flask](https://help.pythonanywhere.com/pages/Flask/).
4. Abra o arquivo **WSGI configuration file** indicado na aba Web e substitua seu conteúdo pelo seguinte:

```python
import os
import sys
from pathlib import Path

projeto = "/home/Eduardo64212/marmitas-porto-estoque"
sys.path.insert(0, projeto)
os.environ["MARMITAS_HTTPS"] = "1"
os.environ["MARMITAS_PROXY"] = "1"
os.environ["MARMITAS_SECRET_KEY"] = (Path(projeto) / "instance" / "secret.key").read_text(encoding="utf-8").strip()

from wsgi import application
```

5. Em **Static files**, configure URL `/static/` para o diretório `/home/Eduardo64212/marmitas-porto-estoque/app/static`. Na aba Web, ative **Force HTTPS** e clique em **Reload**. O HTTPS termina no proxy do PythonAnywhere; não configure certificado no `run.py` para esta implantação.
6. Abra o domínio indicado na aba Web e acesse `/health`. Na região US, o domínio gratuito segue o formato `eduardo64212.pythonanywhere.com`; na região EU, `eduardo64212.eu.pythonanywhere.com`. A rota responde `200` quando a aplicação e as tabelas estão acessíveis, ou `503` quando a verificação do banco falha. Em seguida, entre com o usuário criado no console.

O modo `MARMITAS_PROXY=1` confia em **um** proxy para o protocolo e o endereço de origem. Ative-o somente atrás do proxy confiável do PythonAnywhere; o serviço informa que apenas o último endereço de `X-Forwarded-For` é garantido. O limite de login é aplicado a esse endereço. A aplicação não deve ser exposta diretamente com esse modo ativo. O cookie exige HTTPS, e o aplicativo recusa requisições interpretadas como HTTP. As datas de validade e aproveitamento usam a data do servidor; confira o fuso horário da conta antes do uso.

## Testes automatizados e cobertura

Os testes usam `unittest`, o cliente de teste do Flask e bancos SQLite temporários isolados. O banco local do sistema não é usado pelos testes. Para instalar as dependências de desenvolvimento e executar a suíte no PowerShell:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

Para medir a cobertura das linhas Python do pacote `app` e exibir as linhas não cobertas:

```powershell
.\.venv\Scripts\python.exe -m coverage run --source=app -m unittest discover -s tests -v
.\.venv\Scripts\python.exe -m coverage report -m
```

Opcionalmente, gere um relatório navegável com `.\.venv\Scripts\python.exe -m coverage html` e abra `htmlcov/index.html`. A medição do pacote `app` não inclui modelos HTML, CSS nem scripts da raiz do projeto.

## Integração contínua

O GitHub Actions executa automaticamente o workflow em pushes para a `main`, em pull requests destinados à `main` e por acionamento manual. Em Ubuntu com Python 3.12, o pipeline instala as dependências, compila os arquivos Python, executa os testes e apresenta a cobertura do pacote `app`. O pipeline falha se a compilação ou os testes falharem, ou se a cobertura ficar abaixo de 80%. Os testes utilizam bancos temporários e não precisam de credenciais reais.
