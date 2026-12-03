# Requisitos de produto (PRD)

## Objetivo

Permitir que tutores de cães e gatos organizem cuidados e esclareçam dúvidas cotidianas, com um portal para profissionais revisados pelo gestor. O requisito central da IA é dar uma resposta educativa com fontes quando houver evidência e manter a rotina utilizável quando a integração externa estiver indisponível.

## Situação e público

O projeto tem um modo regular com contas próprias e um modo local de demonstração com dados fictícios. O [relatório de verificação](TEST_REPORT.md) registra os testes executados. A validação de serviços e do ambiente publicado segue o [guia de publicação](PUBLICACAO.md).

| Perfil | Jornada principal |
| --- | --- |
| Tutor | Criar uma conta, fazer uma pergunta geral, cadastrar o pet, registrar um cuidado e consultar a agenda |
| Veterinário | Criar uma conta, informar os dados profissionais, aguardar aprovação, habilitar o segundo fator e atender um pet autorizado pela clínica |
| Gestor | Configurar o segundo fator, verificar o cadastro profissional, aprovar o vínculo com a clínica e acompanhar a operação |

## Requisitos funcionais e critérios de aceite

| ID | Requisito | Critério de aceite |
| --- | --- | --- |
| RF-01 | Cadastro e acesso à conta | Tutor e veterinário informam nome, e-mail e senha. O cadastro cria a sessão automaticamente. Em acessos futuros, usam o e-mail e a senha cadastrados. |
| RF-02 | Cadastro de pets | O tutor cadastra e consulta seu cão ou gato. O perfil e os dados associados aparecem ao entrar novamente. A tentativa de acessar um pet de outro tutor recebe erro de autorização. |
| RF-03 | Histórico e agenda | O tutor registra um cuidado manualmente, visualiza o histórico e acompanha compromissos e pendências na agenda. Concluir ou cancelar um item altera seu estado na tela e o estado persiste ao recarregar. |
| RF-04 | Dúvidas gerais do assistente | Com a integração habilitada, o tutor autenticado faz uma pergunta sobre alimentação ou comportamento antes de cadastrar um pet, abre uma fonte citada e faz uma pergunta de acompanhamento. Uma consulta com evidência insuficiente informa essa condição. Uma indisponibilidade apresenta um estado de erro compreensível e mantém a rotina acessível. |
| RF-05 | Rotina no assistente e alertas de urgência | Com um pet selecionado, a rotina responde a consultas sobre o histórico e pode propor um registro com o tipo e a data. Confirmar duas vezes mantém um único registro. Um relato de ingestão suspeita coberto pela regra local direciona a atendimento veterinário de urgência, inclusive sem chave da IA. |
| RF-06 | Verificação profissional e compartilhamento | A conta profissional só acessa os recursos clínicos após aprovação e autenticação em duas etapas. O veterinário acessa um pet autorizado para a sua clínica. A revogação encerra o acesso pela autorização do tutor. |
| RF-07 | Atendimento e documentos | O veterinário autorizado salva um rascunho, revisa campos e finaliza o atendimento. O fluxo permite registrar um adendo e publicar a orientação ou o documento para o tutor. O tutor acompanha o pedido de cópia e obtém a exportação quando a solicitação é concluída pela clínica. |
| RF-08 | Gestão | O gestor autenticado em dois fatores avalia cadastros, acompanha o estado da clínica, pode suspender uma conta profissional e consulta métricas operacionais do assistente. |

## Requisitos de qualidade

| ID | Requisito | Como verificar |
| --- | --- | --- |
| RNF-01 | Interface em português brasileiro, adaptada ao celular e ao computador | Exercitar login, navegação, troca de modo do assistente e registro de cuidado com mouse, toque e teclado. Conferir foco visível e mensagens de erro legíveis. |
| RNF-02 | Sessões seguras e autorização no servidor | Conferir o uso de HTTPS em produção, o cookie seguro e o bloqueio de mutações sem proteção contra CSRF. Repetir testes de autorização com dois tutores e duas clínicas. |
| RNF-03 | Privacidade e rastreabilidade da IA | Inspecionar a chamada de dúvidas gerais e verificar o envio apenas da pergunta e do trecho recente da conversa. Para uma resposta com evidência, conferir se as citações clicáveis correspondem a fontes autorizadas. Verificar métricas sem conteúdo clínico. |
| RNF-04 | Persistência e operação em produção | Publicar a API e o site com PostgreSQL e configurar Groq para Dúvidas gerais. Após reinício, verificar login, pet e registro já criados. Exercitar a entrada automática pelo cadastro e uma resposta da IA com fontes. |

## Regras de produto

- O assistente de dúvidas gerais responde de forma educativa. Diagnóstico, prescrição, dietas clínicas e atendimento de urgência pertencem à avaliação veterinária.
- O registro sugerido exige confirmação do tutor. A rotina usa os dados do pet selecionado no servidor. Dúvidas gerais recebem o texto informado na conversa.
- O compartilhamento com a clínica tem finalidade, escopo, prazo e opção de revogação. O tutor acessa as orientações e os documentos publicados para ele.
- A exportação de prontuário segue o fluxo de solicitação e revisão pela clínica. O arquivo é gerado sem assinatura digital.
- A agenda atual é consultada no site. Notificações externas, cobrança e assinatura digital são temas para avaliação futura.

## Validação da publicação

A validação reúne três percursos com contas distintas. O tutor cria uma conta, faz uma pergunta geral e registra um cuidado. O veterinário abre uma conta, envia os dados profissionais e o gestor revisa a solicitação. Com a aprovação e o segundo fator, o veterinário recebe a autorização do tutor, finaliza um atendimento e publica um documento. A homologação exige repetir os percursos em ambiente publicado com credenciais configuradas e dados de teste. Consulte o [guia de publicação](PUBLICACAO.md) e a [documentação de segurança](SECURITY.md).
