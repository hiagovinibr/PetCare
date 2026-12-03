# Relatório de verificação — 02/12/2026

## Medição do prontuário

O `cProfile` foi executado antes e depois da mudança no mesmo cenário local em SQLite, com 252 atendimentos e 750 adendos fictícios. A versão anterior consultava os adendos de cada atendimento separadamente. A versão atual busca os adendos em lote para o pet e a clínica e agrupa o resultado por atendimento.

| Medida | Antes | Depois |
| --- | ---: | ---: |
| Operações SQL por leitura do prontuário | 265 | 14 |
| Mediana de 30 leituras | 44,8 ms | 23,6 ms |
| p95 de 30 leituras | 58,4 ms | 31,3 ms |

Execute `python tests/profile_patient.py` a partir da pasta `petcare-ai` para repetir o cenário. Um caminho opcional após o comando salva o arquivo do profiler. Os tempos incluem a consulta e o agrupamento no backend local.

## Resultados históricos da versão 2.1

- A suíte Python passou em 13 de 13 casos com SQLite e com PostgreSQL 17 local. Cobre contas, isolamento de acesso, recuperação de senha, reenvio de confirmação, agenda, documentos e contrato da Responses API. A resposta do provedor foi simulada para testar citações, indisponibilidade e ausência de dados de perfil no payload.
- Em PostgreSQL 17 local, foram exercitados migração e importação da base SQLite, login de conta importada, histórico, confirmação idempotente de cuidado, acesso do veterinário com TOTP, publicação de PDF e exportação do prontuário em ZIP.
- Em Microsoft Edge, foram exercitados os perfis de teste e a interface do assistente em desktop e celular. Os registros da rotina e os alertas locais foram processados pela API. As citações foram verificadas com uma resposta de teste. A suíte de renderização JavaScript passou em 30 cenários.
- Na versão atual, confira o cadastro com entrada automática, a Groq e o banco remoto no ambiente publicado. [Roteiro de publicação](PUBLICACAO.md#6-confira-a-publicação)

## Resultados da versão 2.0

- Integração Python: **12/12 testes aprovados** (2,704 s na execução final), com bancos SQLite temporários.
- JavaScript: `node --check static/app.js` aprovado.
- Renderização sem navegador: **23 verificações aprovadas** usando os payloads de APIs sintéticas e um DOM simulado. Inclui registro/login, bloqueio de conta profissional e MFA, telas e subabas dos três perfis, escape de conteúdo HTML. Não comprova layout ou interação visual.
- Servidor Uvicorn do modo demo iniciou em loopback; teste HTTP em processo local temporário confirmou status 200 para HTML, CSS, JavaScript, ilustração, configuração e API de tutor autenticada (dois pets sintéticos). A tentativa de navegador local Playwright não completou: executável Chromium ausente nesse ambiente. A tentativa de navegador remoto não recebeu autorização de acesso ao servidor local; nenhuma exposição externa realizada. O roteiro E2E foi incluído para execução local.
- A suíte emula respostas do provedor de IA e indisponibilidade. Não houve chamada com credenciais GenAI ou Langfuse reais; o modo determinístico e as métricas locais foram testados. SMTP real não foi exercitado; a confirmação local foi testada.
- Não foi feita homologação clínica, auditoria independente, análise de todos os riscos ou teste de invasão.

| Caso | Status |
|---|---|
| Sessão, CSRF, origem, papel, mass assignment | OK |
| Persistência, datas, tarefas, compromissos e edição | OK |
| Isolamento entre tutores e clínicas, inclusive IA | OK |
| Revogação e escopo de compartilhamento | OK |
| Sugestão de IA com confirmação, cancelamento e idempotência | OK |
| Concorrência/versionamento, finalização e adendo de prontuário | OK |
| Prevenção e registro de tratamento | OK |
| Documentos privados, publicação e cópia revisada | OK |
| Escopo de compromissos | OK |
| Cadastro profissional, empresa obrigatória, aprovação, MFA e anti-replay | OK |
| Métricas locais, provedor emulado e fallback | OK |
| Saída de IA não confiável / proposta inválida não escrita | OK |

## Critérios para aceitação final além do ambiente local

Executar `tests/browser_check.py` no Chromium local e verificar mobile, navegação por teclado e leitores de tela. Exercitar o cadastro e o acesso em homologação, conferir respostas da Groq com dados sintéticos e validar trace e score no Langfuse quando configurado. Realizar revisão de segurança, migração/backup/restore e conformidade definidos em SECURITY.md. A aplicação não deve ser tratada como ambiente apto a prontuários reais antes desses gates.
