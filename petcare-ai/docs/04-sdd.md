# SDD — Desenho técnico do PetCare AI

Este documento especifica os contratos principais da versão implementada. O [PRD](02-prd.md) descreve os objetivos do produto e a [arquitetura](03-arquitetura.md) situa os serviços e as fronteiras de implantação.

## Requisições e sessão

O HTML de entrada é servido em `/` e os arquivos da interface em `/static`. A interface usa `fetch` com credenciais de mesma origem para `/api`. As operações de escrita recebem JSON, passam pela verificação de origem quando presente e exigem `X-CSRF-Token` nas rotas com sessão. Os modelos Pydantic rejeitam campos adicionais e delimitam tamanhos. O navegador pode ler a configuração de disponibilidade em `GET /api/config`.

O cookie `petcare_session` é HttpOnly, usa SameSite Strict, dura até um dia e é Secure em produção. O banco armazena o hash do token da sessão, a expiração, o token CSRF e o estado do MFA para aquela sessão. Senhas são armazenadas com scrypt e salt. As contas profissionais ficam pendentes até a verificação da clínica e do registro pelo gestor. Um contador TOTP aceito fica gravado para impedir replay.

| Fluxo | Rotas principais | Estado e resultado |
| --- | --- | --- |
| Cadastro | `POST /api/auth/register`, `POST /api/auth/verify` | Cria conta pendente e código de verificação. O código expira em 30 minutos e o uso registra o e-mail verificado. Tutores verificados ficam ativos. |
| Reenvio | `POST /api/auth/verification/resend` | Emite código para conta elegível e responde com mensagem genérica. |
| Sessão e MFA | `POST /api/auth/login`, `GET /api/me`, `POST /api/auth/logout`, `POST /api/auth/mfa/setup`, `POST /api/auth/mfa/enable` | O login devolve a sessão e o CSRF ou pede o código TOTP. A ativação de MFA revoga as outras sessões da conta. |
| Recuperação | `POST /api/auth/password/forgot`, `POST /api/auth/password/reset` | A solicitação devolve mensagem genérica. O código tem 20 minutos de validade e uso único. A troca de senha revoga todas as sessões. |
| Verificação profissional | `GET /api/admin/requests`, `POST /api/admin/requests/{user_id}` | O gestor revisa o profissional e vincula a conta aprovada a uma clínica verificada. |

## Modelo de dados e armazenamento

| Grupo | Tabelas | Relações e invariantes |
| --- | --- | --- |
| Identidade | `users`, `clinics`, `sessions`, `verifications`, `password_reset` | Uma conta veterinária pertence a uma clínica. Cada sessão e código referenciam o usuário. |
| Tutor | `pets`, `grants`, `care_events`, `tasks`, `appointments` | Cada pet tem um tutor. Eventos e tarefas apontam para o pet. Um vínculo associa pet e clínica e registra escopo, finalidade, expiração e revogação. |
| Atendimento | `encounters`, `amendments`, `prevention`, `treatments`, `documents`, `copy_requests` | Os registros clínicos referenciam pet, clínica e autor conforme o tipo. Adendos referenciam o atendimento. A cópia referencia o tutor solicitante. |
| Operação | `suggestions`, `audit`, `ai_metrics`, `request_limits`, `schema_migrations` | A confirmação de uma sugestão referencia o evento criado. Auditoria, métricas, limites de requisição e versões de esquema dão suporte à operação. |

A camada [db.py](../db.py) adapta os parâmetros SQL para o driver em uso. O SQLite utiliza chaves estrangeiras, WAL e transações de escrita com `BEGIN IMMEDIATE`. Em PostgreSQL, transações de escrita são serializadas por um bloqueio consultivo associado à transação. Um bloqueio de esquema coordena a primeira aplicação de cada migração em PostgreSQL. Uma exceção antes da conclusão da transação reverte as alterações.

A CLI em [manage.py](../manage.py) oferece `init-db`, `create-admin`, `list-professionals` e `import-sqlite --source <arquivo>`. A importação lê a origem sem alterá-la, valida o destino regular vazio e copia os registros em uma transação. Sessões, códigos de recuperação de senha e contadores de requisições começam do zero no destino.

## Acesso aos registros e transições

- **Pet e rotina.** Rotas `/api/tutor/pets` e seus sub-recursos verificam a propriedade do pet antes de ler ou gravar. A conclusão de uma tarefa cria o evento correspondente na mesma operação e pedidos repetidos podem recuperar o identificador já gravado. A agenda recebe compromissos e atualizações de estado.
- **Clínica.** O cadastro deixa o veterinário pendente. O painel do gestor processa aprovação ou suspensão. As operações de atendimento resolvem o usuário, o pet e a clínica no backend. Um vínculo ativo exige prazo válido e ausência de revogação. O escopo `profile` compartilha o perfil e o escopo `routine` também autoriza dados de rotina. O servidor permite consultar registros próprios da clínica em situações específicas após o fim do vínculo.
- **Atendimento.** `POST /api/pro/encounters` cria um rascunho. A edição e a finalização exigem a versão atual. Uma divergência de versão produz conflito, e o atendimento finalizado recebe alterações por `/api/pro/encounters/{eid}/amend`. O tutor vê o resumo publicado e os campos que a API expõe ao perfil.
- **Documentos.** `POST /api/pro/patients/{pid}/documents` aceita conteúdo textual, PDF ou ambos. Para o PDF, o backend verifica extensão, assinatura inicial e tamanho, calcula SHA-256 e guarda o anexo no banco. O limite de envio é 3 MiB no ambiente publicado e 4 MiB local. A quantidade é anunciada em `max_pdf_mb` pela configuração da API. O estado de publicação controla a visibilidade para o tutor.
- **Cópia do prontuário.** O tutor solicita por `POST /api/tutor/pets/{pid}/copies` e o veterinário da clínica revisa por `POST /api/pro/copies/{rid}`. O arquivo entregue reúne um JSON e os PDFs, considera o instante de entrega como corte dos registros e é transmitido em ZIP. O download do tutor fica em `GET /api/tutor/copies/{rid}/download`. A trilha de auditoria registra ações com identificadores e horário.

## Contrato do assistente

A rota autenticada `POST /api/ai/tutor` aceita `scope` com valor `general` ou `routine`. Em solicitações sem escopo explícito, a presença de `pet_id` seleciona a rotina.

```json
{
  "scope": "general",
  "pet_id": null,
  "message": "Posso oferecer manga para o meu cachorro?",
  "history": []
}
```

| Entrada ou resposta | Regra |
| --- | --- |
| `message` | De 1 a 1.000 caracteres. A rotina requer um `pet_id` próprio. |
| `history` | Até 6 mensagens de `user` ou `assistant` e até 4.000 caracteres por mensagem. A rotina usa até 60 eventos recentes e 80 tarefas da base do PetCare. |
| `intent=knowledge` | Resposta educativa com `answer`, `sources` e `mode`. Cada fonte tem `title` e `url`. Os marcadores numéricos do texto apontam para esses links no navegador. |
| `intent=clarify` | Pede dados adicionais, como espécie, situação ou data. O assistente geral usa esta saída quando a resposta concluída carece de fonte válida. |
| `intent=safety` | Orientação de urgência pelas regras locais. Em dúvidas gerais, a avaliação ocorre antes da chamada externa. |
| `intent=propose` | Sugestão de registro de rotina com `suggestion_id`, tipo e data. O evento só é gravado em `POST /api/ai/suggestions/{sid}/confirm`. |

A Groq recebe apenas a mensagem geral e o trecho de conversa entregue pela interface. A integração informa os domínios autorizados na configuração de busca e confere domínio e protocolo das URLs retornadas pela ferramenta. A interface escapa o texto e exibe os links validados junto da resposta. O [prompt educativo](../prompts/knowledge.txt) orienta respostas curtas e identifica situações que exigem avaliação veterinária.

A rotina e o alerta local funcionam sem chave. Uma falha do provedor de dúvidas gerais gera `503` e a interface mantém a pergunta para nova tentativa. Uma sugestão tem um dia de validade. A confirmação verifica usuário, estado, tipo e data, reutiliza o evento em caso de confirmação repetida e retorna conflito após expiração ou cancelamento. Vacinas e medicamentos exigem lançamento manual. A revisão em `POST /api/ai/pro/{eid}` trabalha com achados de preenchimento e consistência de um rascunho.

## Erros e verificação

| Situação | Resultado previsto |
| --- | --- |
| Sessão ausente ou expirada | `401`. O cliente pode voltar ao login. |
| CSRF inválido, perfil incorreto ou conta sem etapa obrigatória | `403`. |
| Identificador fora do escopo autorizado | `404` nas consultas de recursos com propriedade ou abrangência de clínica. |
| Dados inválidos ou conflito de versão ou estado | `422` para entrada inválida. `409` para conflito de versão ou estado já encerrado em rotas aplicáveis. |
| Volume de requisições excessivo | `429`. Produção persiste os contadores no PostgreSQL. Quando a IA geral está habilitada, o teto é de 8 por minuto e de 30 por janela de 24 horas por tutor. A janela global tem teto padrão de 300, ajustável por `AI_DAILY_LIMIT`. |
| Dependência externa desabilitada ou temporariamente indisponível | `503` para as operações afetadas. |

O [teste de sistema](../tests/test_system.py) cobre acesso entre contas, criação de rotina, compartilhamento, documentos, cópias e os contratos de autenticação e IA. A [verificação de interface](../tests/ui_render_check.cjs) exercita a renderização com dados sintéticos. O [roteiro de navegador](../tests/browser_check.py) verifica os principais fluxos em desktop e celular.

Consulte o [relatório de testes](TEST_REPORT.md) para os resultados observados, [segurança](SECURITY.md) para os controles e o [guia de publicação](PUBLICACAO.md) para validação com os provedores configurados.
