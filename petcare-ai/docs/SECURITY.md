# Segurança e critérios de produção

## Modelo de ameaça
* Usuário sem sessão; tutor tentando IDs de outro tutor; veterinário de outra clínica ou sem vínculo ativo; conta pendente/suspensa; manipulação de role/clinic_id; CSRF; injeção SQL e XSS; arquivos maliciosos; prompt injection; vazamento a provedores de IA e telemetria.
* Registros domésticos separados dos dados clínicos; vínculo expira/revogável; cada rota resolve o usuário e os recursos autorizados no backend. Gestor não é profissional clínico. Resumo publicado é uma projeção explícita, não o prontuário interno.
* Cookies HttpOnly/SameSite e Secure em produção, sessões com token hash, CSRF nas mutações autenticadas, senha scrypt e consultas parametrizadas. O PostgreSQL armazena os limites de requisição compartilhados entre instâncias. O e-mail informado no cadastro serve como identificador da conta. TOTP é obrigatório para o acesso aos portais clínico e de gestão e cada código aceito só pode ser usado uma vez. Chaves de APIs ficam no servidor.
* Upload de PDF com limite e validação de extensão/assinatura, armazenado em banco privado, download com autorização e cabeçalhos de proteção. Assinatura PDF não comprova que o arquivo seja seguro. Não renderizar PDF arbitrário dentro da aplicação.
* A auditoria atual registra ações e identificadores em tabelas modificáveis. Segredos TOTP exigem proteção no banco e nos backups.
* A Groq recebe a pergunta geral e até seis mensagens da conversa atual quando a função está habilitada. O histórico de rotina e o prontuário ficam no aplicativo. A busca recebe uma lista de domínios veterinários autorizados e o backend valida os links retornados pela ferramenta. O registro derivado da rotina sempre exige confirmação. A triagem local de urgência cobre apenas sinais selecionados. A telemetria armazena métricas operacionais.

## Gates obrigatórios antes de um piloto real
1. Revisar bases legais, retenção, transparência, direitos e resposta a incidentes com equipe responsável por LGPD; confirmar requisitos de registro, guarda, cópia, documentação e assinatura com CFMV/CRMV e assessoria. Fazer avaliação de impacto e contratos dos provedores. Verificação manual de CRMV/empresa com registros oficiais.
2. Aplicar as migrações no banco PostgreSQL indicado no [guia](PUBLICACAO.md). Revisar o isolamento, o rollback e os testes de autorização com a infraestrutura escolhida. Definir escopos de equipe e separar dados e chaves de produção dos demais ambientes.
3. Conferir HTTPS, cookies Secure, HSTS, origem e limites compartilhados no ambiente publicado. Proteger segredos TOTP, definir rotação, configurar alertas de abuso e verificar a criptografia do banco e dos backups.
4. Storage privado com quarentena e análise antimalware, restrições de download, backups cifrados, retenção, testes de restauração e trilha de auditoria resistente a adulteração. Documentos com assinatura válida, quando exigida, em fluxo profissional validado.
5. Testes de browser desktop/mobile e acessibilidade por teclado/leitor de tela, scan de dependências, SAST, secrets scan, DAST em staging autorizado, revisão de código independente e pentest. Corrigir e retestar todos os achados relevantes. Nenhum crítico/alto aberto; gestão formal dos restantes.
6. Testar IA com casos sintéticos de ambiguidades, urgências, solicitações médicas, dados faltantes, prompt injection e sugestões incorretas; verificar vazamento e abstenção, revisão humana, custo e latência. Medir falsos positivos/negativos sem prometer diagnóstico. Verificar traces reais no Langfuse; inspecionar payload, retenção e controles de acesso, revisar auto-instrumentação, confirmar score e fallback.
7. Validar o cadastro, os limites de tentativas de login e o encerramento de sessões no ambiente publicado. Definir canais de suporte e resposta a incidentes. Só liberar dados clínicos reais após aceite técnico, jurídico e clínico.

Referências para a equipe: OWASP ASVS https://owasp.org/www-project-application-security-verification-standard/ ; LGPD https://www.planalto.gov.br/ccivil_03/_ato2015-2018/2018/lei/l13709.htm ; Conselho Federal de Medicina Veterinária https://www.cfmv.gov.br/ ; manual Langfuse https://langfuse.com/docs/ .

**Não se afirma ausência de vulnerabilidades, homologação CFMV ou conformidade legal automática.** O que foi implementado e testado localmente está descrito no relatório.
