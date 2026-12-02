# Arquitetura do PetCare AI

O PetCare AI é uma aplicação web para tutores de cães e gatos, profissionais veterinários e gestores. O navegador entrega as telas, o FastAPI aplica as regras de acesso e o banco mantém contas, cuidados, agenda e registros clínicos. A interface e a API usam a mesma origem.

## Visão de componentes

```mermaid
flowchart LR
    T["Tutor"]
    V["Veterinário"]
    G["Gestor"]

    subgraph PC["PetCare AI"]
        UI["HTML, CSS e JavaScript"]
        API["FastAPI"]
        AUTH["Contas, sessões e permissões"]
        CARE["Pets, agenda e portal clínico"]
        AI["Assistente e revisão"]
        DB["Camada de persistência"]
        CLI["Comandos administrativos"]
        UI -->|"JSON e arquivos na mesma origem"| API
        API --> AUTH
        API --> CARE
        API --> AI
        AUTH --> DB
        CARE --> DB
        AI -->|"Histórico autorizado e métricas"| DB
        CLI --> DB
    end

    T --> UI
    V --> UI
    G --> UI
    DB -->|"Produção"| PG[("PostgreSQL")]
    DB -->|"Desenvolvimento"| SQ[("SQLite")]
    AUTH -->|"Confirmação e recuperação"| MAIL["Resend ou SMTP"]
    AI -->|"Perguntas gerais"| OAI["OpenAI Responses e busca"]
    AI -.->|"Revisão estrutural opcional"| PRO["Endpoint compatível"]
    AI -.->|"Metadados opcionais"| LF["Langfuse"]
```

| Componente | Responsabilidade | Código |
| --- | --- | --- |
| Interface | Navegação por perfil, formulários, chamada à API, conversa e renderização de fontes. | [HTML](../static/index.html), [JavaScript](../static/app.js), [CSS](../static/style.css) |
| API | Autenticação, autorização, validação de entrada, regras de negócio e entrega de arquivos. | [app.py](../app.py) |
| Assistente | Consulta local à rotina, aviso de urgência, integração de perguntas gerais, revisão estrutural e métricas. | [ai.py](../ai.py), [prompts](../prompts/) |
| Persistência | Conexões, migrações, transações, importação, auditoria e carga local de demonstração. | [db.py](../db.py) |
| Operação | Inicialização local, criação de gestor, migração de tabelas e importação de dados. | [run.py](../run.py), [manage.py](../manage.py) |

## Fronteiras de acesso

O tutor administra os próprios pets e decide qual clínica verificada pode acessar as informações autorizadas, por qual prazo. O veterinário atende no contexto da sua clínica e registra atendimentos, documentos e orientações conforme o vínculo. A revogação interrompe novas operações que exigem vínculo ativo. O servidor aplica regras específicas para consultar registros clínicos existentes e baixar cópias autorizadas. O gestor aprova profissionais, administra as clínicas e acompanha métricas operacionais.

O FastAPI resolve o perfil e o recurso em cada requisição autenticada. A sessão usa um cookie HttpOnly e recebe um token CSRF para operações de escrita. A autenticação em duas etapas libera o acesso de veterinários e gestores às suas áreas. O navegador recebe os campos permitidos pela API para cada operação.

## Caminhos do assistente

| Caminho | Dados usados | Resultado |
| --- | --- | --- |
| Dúvidas gerais | Texto digitado e até seis mensagens recentes da conversa. A OpenAI recebe esse conteúdo quando configurada. | Resposta educativa com citações associadas a fontes de domínios veterinários autorizados. O sistema pede detalhes quando não encontra base suficiente. |
| Rotina do pet | Histórico e agenda do pet selecionado e autorizado. O processamento ocorre no servidor PetCare. | Consulta a registros e proposta de cuidado. Para registrar, o tutor revisa e confirma. |
| Alerta local | Texto com sinais de urgência ou suspeita de ingestão que correspondem às regras locais. | Orientação imediata para buscar atendimento veterinário, disponível mesmo sem configuração do modelo. |
| Revisão profissional | Campos do rascunho no PetCare. A integração opcional recebe apenas indicadores de preenchimento e consistência. | Achados estruturais para revisão de um veterinário. |

A conversa geral funciona antes do cadastro de um pet. Perfil, prontuário e histórico de rotina permanecem no PetCare. A base guarda as métricas operacionais da IA, incluindo estado, latência e contagem de tokens quando informada pelo provedor.

## Ambientes e publicação

| Ambiente | Aplicação | Banco | Serviços externos |
| --- | --- | --- | --- |
| Desenvolvimento regular | `python run.py` inicia o Uvicorn em loopback. | SQLite por padrão. Pode usar PostgreSQL via `DATABASE_URL`. | E-mail real quando configurado. Código de verificação e recuperação no terminal no modo local. Perguntas gerais usam `OPENAI_API_KEY` quando definida. |
| Demonstração | `python run.py --demo` ativa os perfis fictícios localmente. | `data/demo.sqlite3`, separado da base regular. | Habilitados conforme a configuração local. Use dados fictícios. |
| Produção | A Vercel executa o mesmo `app.py`, com HTTPS e cookies Secure. | PostgreSQL com TLS via `DATABASE_URL`. A URL com pool do Neon é a opção descrita no guia. | O provedor de e-mail entrega códigos. A OpenAI executa a pesquisa quando a chave está configurada. |

O GitHub armazena e versiona o código. A Vercel publica a interface e executa a API no mesmo domínio. O GitHub Pages entrega arquivos estáticos e, se adotado para a interface, exige hospedagem separada para a API e adaptação do login. A configuração, as credenciais e o banco de Preview ficam em um ambiente próprio.

## Decisões operacionais

- A aplicação reúne as rotas web, as regras de autorização e a persistência em um único serviço. Isso mantém sessão e chamadas da interface na mesma origem.
- A inicialização aplica o esquema idempotente. O mesmo procedimento está disponível pela CLI. A importação opcional lê a base SQLite regular e grava os registros em um PostgreSQL vazio em uma transação.
- O PostgreSQL mantém também os documentos publicados, a auditoria e os limites de solicitação. A duração do vínculo com a clínica é verificada a partir do banco.
- Maior volume de anexos, política de retenção, restauração de backups, verificação de arquivos e observabilidade externa são itens de evolução ou validação operacional. A publicação deve ser conferida com serviços reais e dados fictícios antes do uso clínico.

Veja o [desenho detalhado](04-sdd.md), o [guia de publicação](PUBLICACAO.md) e os [controles operacionais](SECURITY.md).
