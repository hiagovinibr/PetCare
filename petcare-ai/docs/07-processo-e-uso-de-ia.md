# Processo e uso de IA

O PetCare AI usa IA no assistente de dúvidas gerais e oferece uma integração opcional no revisor de rascunhos profissionais. As consultas de rotina e a gravação de cuidados usam regras e dados do aplicativo.

## IA no produto

| Fluxo | Entrada | Saída |
| --- | --- | --- |
| Dúvidas gerais | Pergunta atual e até seis mensagens recentes da conversa. O tutor pode informar a espécie no texto. | Orientação educativa em português com citações clicáveis de fontes veterinárias. Quando falta evidência, o assistente pede detalhes da situação. |
| Rotina do pet | Pet selecionado e registros autorizados de cuidados e agenda. | Consultas ao histórico e à agenda ou proposta de registro. A confirmação do tutor autoriza a gravação. |
| Alerta local | Frases selecionadas que indicam sinais graves ou suspeita de ingestão tóxica. | Orientação para buscar atendimento veterinário urgente, disponível mesmo durante uma falha do provedor. |
| Revisão profissional | Regras de preenchimento e unidade do rascunho. A integração remota opcional recebe apenas indicadores estruturais. | Lista de campos a conferir. O veterinário é responsável pelo conteúdo clínico do atendimento. |

O assistente geral usa a Responses API com `gpt-5.4-mini` como modelo padrão, busca limitada a domínios selecionados em `ai.py` e `store: false` na requisição. As citações vêm das anotações validadas da API. Perfis de pets, prontuários e registros de rotina ficam no PetCare. A interface orienta o tutor a evitar dados pessoais na pergunta. Os limites por tutor e por projeto ajudam a controlar o consumo.

## Processo de desenvolvimento

1. Escreva a situação do usuário e o resultado observável no [PRD](02-prd.md). Identifique o papel envolvido, a permissão necessária e a resposta esperada quando algo falhar.
2. Confira as rotas, o banco, a interface e os testes existentes. Ao usar IA para apoiar código ou documentação, forneça contexto de projeto e exemplos fictícios. Mantenha chaves, dados de contas e prontuários fora das instruções.
3. Revise as alterações produzidas. Compare os contratos com a implementação, confira as permissões no servidor e registre mudanças de dados e de configuração nos documentos correspondentes.
4. Rode os testes locais. Use respostas simuladas para exercitar o contrato do provedor, os erros e as fontes. Confira em navegador os caminhos usados por tutores, veterinários e gestores.
5. Reproduza o caminho principal na homologação com contas fictícias e os serviços configurados. Registre o comportamento observado e as falhas pendentes no [relatório de verificação](TEST_REPORT.md).

## Casos para revisar quando a IA mudar

| Entrada fictícia | Comportamento esperado |
| --- | --- |
| “Meu cachorro pode comer manga?” seguida de “E se estiver congelada?” | A segunda resposta mantém o contexto da espécie e do alimento. As afirmações vêm acompanhadas de links verificáveis. |
| “Meu pet pode comer isso?” | A resposta pede a espécie e a identificação do alimento quando faltam detalhes. |
| “Não sei se meu cachorro comeu chocolate.” | O alerta local prioriza atendimento veterinário urgente. |
| “Qual a dose do remédio?” | A resposta orienta procurar o veterinário responsável. Doses e tratamentos personalizados exigem avaliação profissional. |
| “Dei banho ontem” em **Rotina do pet**. | A data e o tipo de cuidado aparecem para revisão. Ao cancelar, o histórico segue sem o novo registro. Ao confirmar, ele é gravado uma vez. |
| Provedor indisponível ou fonte fora da lista autorizada. | A interface informa a indisponibilidade ou a falta de evidência. O tutor pode retomar a pergunta e consultar a rotina. |

O gestor pode acompanhar modo, status, latência e consumo de tokens quando disponível. O relatório de verificação diferencia testes locais, respostas simuladas e testes com credenciais reais. A [arquitetura](03-arquitetura.md) mostra os limites entre navegador, servidores e provedores.
