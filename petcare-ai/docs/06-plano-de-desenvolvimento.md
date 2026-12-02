# Plano de desenvolvimento

O objetivo da próxima entrega é colocar no ar o fluxo completo de um tutor, do cadastro à primeira consulta com fontes, e validar o acesso profissional com contas de teste. Os estados deste plano se referem à versão presente no repositório.

## Ponto de partida

| Área | Estado |
| --- | --- |
| Contas | Cadastro, confirmação, reenvio, recuperação de senha e sessões implementados. Veterinários e gestores usam autenticação em duas etapas. |
| Rotina | O tutor cadastra cães e gatos, registra cuidados e acompanha a agenda no site. |
| Assistente | Dúvidas gerais integram a Responses API. A rotina consulta os registros do pet e só grava sugestões após confirmação. |
| Portal profissional | O veterinário acessa pacientes autorizados e pode registrar atendimentos, publicar documentos e atender pedidos de cópia. O gestor revisa cadastros e acompanha métricas. |
| Persistência | SQLite em desenvolvimento e PostgreSQL para publicação. A CLI aplica migrações e importa uma base SQLite regular para um PostgreSQL vazio. |
| Homologação | A suíte local passou em SQLite e PostgreSQL. OpenAI, e-mail transacional e a publicação precisam de conferência com os serviços configurados. |

## Etapas

| Ordem | Entrega | Critério de saída |
| --- | --- | --- |
| 1 | Configurar homologação na Vercel com Neon, um remetente transacional e uma chave da OpenAI com orçamento definido. | O site abre por HTTPS, os arquivos da interface carregam, o banco inicia e os registros fictícios continuam disponíveis após um redeploy. |
| 2 | Validar a jornada do tutor em desktop e celular. | Cadastro, reenvio, recuperação de senha, criação de pet, registro de cuidado e agenda funcionam do início ao fim. A recuperação invalida a sessão anterior. |
| 3 | Exercitar o assistente com perguntas fictícias de alimentação, comportamento e rotina. | Uma pergunta com evidência apresenta fontes clicáveis. Uma pergunta sem evidência pede contexto. A interface preserva o texto em caso de indisponibilidade. Um registro só aparece após a confirmação. |
| 4 | Validar a jornada clínica com tutor, veterinário e gestor de teste. | A aprovação e o segundo fator liberam o acesso profissional. A clínica só acessa o escopo autorizado e a revogação bloqueia novas operações. Um PDF autorizado e uma cópia em ZIP podem ser baixados. |
| 5 | Preparar a abertura do site. | A equipe responsável valida backups e restauração, retenção de dados, suporte e resposta a incidentes. O uso de prontuários reais segue a revisão descrita em [Segurança](SECURITY.md). |
| 6 | Acompanhar as primeiras semanas de uso. | A equipe revisa entrega de e-mail, taxa de conclusão do primeiro cadastro de pet, respostas com fontes, indisponibilidade, latência e consumo da IA. Os resultados orientam a próxima entrega. |

## Pendências e decisões

- A conta do gestor deve ser criada no banco do ambiente correspondente. A importação de dados regulares, quando necessária, vem antes da criação de novas contas nesse banco.
- A homologação usa contas e prontuários fictícios. As credenciais e a base de produção ficam em um ambiente separado.
- A agenda atual exibe compromissos dentro do site. Notificações externas e novos tipos de pet entram no planejamento conforme o uso observado.
- Mudanças de modelo, prompt ou conjunto de fontes exigem nova conferência de perguntas comuns, perguntas raras e situações urgentes. Os cenários estão em [Processo e uso de IA](07-processo-e-uso-de-ia.md).

Os comandos operacionais e o roteiro de conferência estão no [guia de publicação](PUBLICACAO.md). A cobertura verificada está no [relatório de testes](TEST_REPORT.md).
