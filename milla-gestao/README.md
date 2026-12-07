# Millá Gestão

MVP web para uma pequena cafeteria, com cadastro de produtos, controle de estoque e registro de vendas.

## Funcionalidades
- Login de usuário.
- Cadastro, consulta e edição de produtos.
- Registro de vendas com um ou mais itens.
- Validação de estoque e baixa automática após venda.
- Histórico das últimas 100 vendas e detalhamento.
- Avisos de produtos no estoque mínimo.

## Tecnologias
Python 3.12, Flask 3, Flask-WTF, HTML5, CSS3, Bootstrap 5 via CDN e SQLite.

## Instalação — Windows PowerShell
```powershell
py -3.12 -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python create_admin.py
python app.py
```
Acesse http://127.0.0.1:5000.

## Instalação — Linux/macOS
```bash
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python create_admin.py
python app.py
```

O primeiro usuário é criado pelo comando `python create_admin.py`. A senha deve ter pelo menos 12 caracteres e é armazenada com hash scrypt via Werkzeug.

## Configuração
O banco é criado automaticamente em `instance/milla.sqlite3`. Para implantação, configure uma chave secreta forte na variável `SECRET_KEY`; em HTTPS configure também `COOKIE_SECURE=1`. Nunca publique `.env`, senhas ou o arquivo SQLite.

## Estrutura
- `app.py`: rotas, sessões e ligação entre telas e serviços.
- `services.py`: validações e regras de negócio.
- `database.py`: esquema e conexão SQLite.
- `templates/`: páginas HTML.
- `static/css/`: estilos.
- `create_admin.py`: criação do primeiro usuário.
- `tests/`: espaço para testes automatizados.

## Modelo de dados
`users` guarda usuários e hashes de senha; `products` guarda catálogo, preços em centavos e estoque; `sales` guarda o cabeçalho da venda; `sale_items` registra os produtos, quantidades e preços no momento da venda. A venda e a baixa de estoque são gravadas na mesma transação SQLite.

## Segurança e limitações
O MVP utiliza hash scrypt, proteção CSRF, consultas SQL parametrizadas, validação no servidor, sessão HttpOnly/SameSite e autenticação nas rotas operacionais. É um protótipo acadêmico: antes de uso real, configure segredo forte, HTTPS, backups e proteção contra tentativas repetidas de login. SQLite atende ao protótipo local; para múltiplos acessos remotos simultâneos, avalie PostgreSQL. O Bootstrap via CDN depende de internet.
