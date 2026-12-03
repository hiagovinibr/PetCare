# PetCare AI

Site de rotina e cuidados para tutores de cães e gatos, com um portal para veterinários e outro para gestão. O site usa contas próprias por padrão. Para colocar a interface, a API, o banco e os serviços externos no ar, siga o [guia de publicação na Vercel com PostgreSQL](docs/PUBLICACAO.md).

## Documentação do projeto

1. [Modelo de negócio](docs/01-modelo-de-negocio.md)
2. [Requisitos do produto (PRD)](docs/02-prd.md)
3. [Arquitetura](docs/03-arquitetura.md)
4. [Especificação de design de software (SDD)](docs/04-sdd.md)
5. [Wireframes e jornadas](docs/05-wireframes.md)
6. [Plano de desenvolvimento](docs/06-plano-de-desenvolvimento.md)
7. [Processo e uso de IA](docs/07-processo-e-uso-de-ia.md)

Abra o [wireframe simulado](docs/wireframe-simulado.html) no navegador para explorar as telas com dados fictícios. O arquivo funciona sem iniciar o servidor.

## Executar no Windows

Abra PowerShell na pasta `petcare-ai`, com Python 3.13 instalado.

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item .env.example .env
.\.venv\Scripts\python.exe run.py
```

No Linux ou macOS, use `python3 -m venv .venv`, `.venv/bin/python` e `cp .env.example .env` nos comandos equivalentes. Abra **http://127.0.0.1:8000**.

- Escolha **Tutor** ou **Veterinário** e crie uma conta com nome, e-mail e senha. O cadastro abre a sessão automaticamente. O tutor já pode usar a conta. O veterinário informa CRMV, UF e estabelecimento no portal para análise do gestor.
- O banco local padrão é `data/petcare.sqlite3`. Para usar PostgreSQL, configure `DATABASE_URL` em `.env`. As tabelas são preparadas na inicialização.
- Para testar com contas e dados fictícios, rode `python run.py --demo`. O comando usa a base separada `data/demo.sqlite3`, mesmo quando houver uma URL PostgreSQL na configuração local.
- Para liberar o portal clínico, crie um gestor com `python manage.py create-admin --name "Gestor" --email gestor@exemplo.com.br`. O gestor entra pelo login normal, configura autenticação em duas etapas e verifica manualmente CRMV e vínculo com a clínica. Consulte o [guia de publicação](docs/PUBLICACAO.md) para criar o gestor no banco remoto.

## Usar o assistente

**Dúvidas gerais** aceita perguntas sobre alimentos, petiscos, hábitos e comportamento. Funciona antes do cadastro do primeiro pet. Para ativar, preencha `GROQ_API_KEY` em `.env` e reinicie o servidor. O padrão é o GPT-OSS 20B hospedado pela Groq, com busca na web e links validados de fontes veterinárias. A Groq recebe a pergunta e os últimos turnos daquela conversa. Prontuário, perfil e histórico de rotina ficam no PetCare. Evite incluir dados pessoais na pergunta. [Busca na Groq](https://console.groq.com/docs/tool-use/built-in-tools/browser-search) · [Limites da Groq](https://console.groq.com/docs/rate-limits)

**Rotina do pet** consulta o histórico e a agenda após a seleção do pet. Funciona sem chave. Experimente *“Quando foi o último banho?”* ou *“Dei banho ontem”*. O cuidado sugerido é gravado somente após a sua confirmação. Alertas locais de emergência também funcionam sem chave.

A revisão profissional confere campos de rascunhos e unidades. Opcionalmente, use `AI_BASE_URL`, `AI_MODEL`, `AI_API_KEY` e `AI_ALLOW_CONTEXT=1` para priorizar os achados com um endpoint de chat compatível. Essa integração transmite somente indicadores de preenchimento e consistência. Para métricas externas no Langfuse, instale `requirements-ai.txt` e configure as variáveis da chave e região listadas em `.env.example`. O portal do gestor registra métricas operacionais mesmo sem Langfuse.

## Recursos

| Perfil | Recursos |
| --- | --- |
| Tutor | Perfis de pets, histórico, alimentação, agenda interna, compromissos, compartilhamento com a clínica, documentos, pedidos de cópia e perguntas à IA |
| Veterinário | Agenda, pacientes autorizados, atendimentos, adendos, prevenção, tratamentos registrados, publicação de documentos em PDF e exportação de prontuário |
| Gestor | Aprovação de profissionais, gestão de clínicas, suspensão de contas e métricas da IA |

A agenda exibe compromissos no site. Os PDFs e o ZIP de prontuário são disponibilizados apenas aos perfis autorizados. O projeto gera arquivos de exportação sem assinatura digital. Veja [segurança e operação](docs/SECURITY.md) antes de processar registros clínicos reais.

## Testes

```bash
python -m unittest discover -s tests -v
node --check static/app.js
node tests/ui_render_check.cjs
```

A suíte usa dados fictícios. Para executar o roteiro em navegador, instale Playwright com `python -m pip install playwright` e `python -m playwright install chromium`. Inicie o site em modo demo na porta 8765 em um terminal e execute `python tests/browser_check.py` em outro. Consulte o cabeçalho do script para opções e diretório das capturas.
