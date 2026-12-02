# Gastos do Mês API

API REST pequena para registrar despesas e acompanhar os totais de cada mês. Os dados ficam em um arquivo SQLite local, então não é preciso configurar um servidor de banco.

## Rodar localmente

Requer Python 3.11 ou superior.

```powershell
py -3 -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn app.main:app --reload
```

A documentação interativa fica em http://127.0.0.1:8000/docs.

Por padrão, o banco é criado em `data/gastos.db`. Para usar outro arquivo, defina `DATABASE_PATH` antes de iniciar a aplicação.

## Rotas

| Método | Rota | Uso |
| --- | --- | --- |
| GET | `/health` | Verifica se a API está no ar |
| POST | `/transactions` | Registra uma despesa |
| GET | `/transactions` | Lista despesas; aceita `month=AAAA-MM` e `category` |
| GET | `/transactions/{id}` | Busca uma despesa |
| PUT | `/transactions/{id}` | Atualiza uma despesa |
| DELETE | `/transactions/{id}` | Remove uma despesa |
| GET | `/summary?month=AAAA-MM` | Mostra o total do mês e a divisão por categoria |

Exemplo de cadastro:

```json
{
  "description": "Compras da semana",
  "category": "Mercado",
  "amount": 186.4,
  "spent_on": "2026-12-01"
}
```

## Estrutura

```text
app/
  database.py   # Conexão e criação das tabelas SQLite
  main.py       # Rotas e inicialização da API
  schemas.py    # Validação dos dados de entrada e saída
```

É um projeto de estudo para uso local. Não inclui contas de usuário nem autenticação.
