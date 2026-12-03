# Wireframes do PetCare AI

Abra o [wireframe interativo](wireframe-simulado.html) diretamente no navegador. Ele usa nomes, atividades e resultados fictícios e funciona como arquivo HTML local. Os cliques alteram apenas a sessão do protótipo. Recarregue a página para reiniciar o cenário.

## Mapa de telas

```mermaid
flowchart TD
    E["Entrada"] --> T["Área do tutor"]
    E --> V["Área veterinária"]
    E --> G["Área de gestão"]
    T --> TP["Meus pets"]
    T --> TA["Agenda"]
    T --> TI["Assistente IA"]
    TP --> TH["Perfil e histórico"]
    TI --> Q["Dúvidas gerais"]
    TI --> R["Rotina com pet selecionado"]
    R --> C["Revisar e confirmar registro"]
    V --> VP["Pacientes"]
    V --> VA["Agenda"]
    V --> VR["Revisão IA do rascunho"]
    G --> GV["Verificações"]
    G --> GO["Observabilidade"]
```

## Entrada e navegação

| Tela | Estrutura | Ação principal |
| --- | --- | --- |
| Entrada | Identidade visual, descrição breve e cartões por perfil | Escolher um perfil para explorar o protótipo |
| Conta | Escolha de perfil, login com e-mail e senha e cadastro com nome, e-mail e senha. Veterinários e gestores usam TOTP | Acessar uma conta existente ou criar uma conta com entrada automática |
| Navegação interna | Cabeçalho com perfil e destinos da área. No celular, os destinos ficam agrupados sob o cabeçalho do wireframe | Alternar de seção dentro do perfil |

## Área do tutor

| Tela | Estrutura | Ação principal e retorno |
| --- | --- | --- |
| Início | Pet em destaque, resumo de cuidados, próximas atividades e atalho do assistente | Abrir o assistente ou consultar a agenda |
| Meus pets | Lista de perfis e painel de detalhes com espécie e histórico | Selecionar um pet e conferir os registros |
| Agenda | Lista cronológica com pet e estado de cada cuidado | Concluir um cuidado e visualizar a alteração no item |
| Assistente IA | Seletor de escopo, entrada, atalhos de perguntas e histórico da conversa | Escolher o escopo, enviar a mensagem e ler o retorno |
| Dúvidas gerais | Mensagem e resposta educativa. Na aplicação, a resposta pode trazer links de fontes veterinárias | Perguntar sobre alimentação ou comportamento antes mesmo de cadastrar um pet |
| Rotina do pet | Seletor do pet e proposta de registro | Revisar pet, cuidado e data. Confirmar para exibir o item no histórico fictício |

Na implementação, o formulário de cadastro e os detalhes de compartilhamento, documentos e orientações clínicas integram **Meus pets**. O protótipo concentra essa tela na seleção de perfil e na leitura do histórico.

## Área veterinária e gestão

| Tela | Estrutura | Ação principal e retorno |
| --- | --- | --- |
| Hoje e Agenda | Resumo de atendimento e compromissos da clínica | Abrir a lista de pacientes e consultar horários |
| Pacientes | Relação de pets com acesso clínico. O painel exibe apenas dados sintéticos | Selecionar um paciente e abrir a revisão |
| Revisão IA | Painel de rascunho com campos avaliados e pendências | Simular a revisão estrutural e ler o campo que requer atenção |
| Verificações | Solicitação com clínica, CRMV fictício, estado e controle de decisão | Aprovar o cadastro simulado e ver o estado atualizado |
| Observabilidade | Últimas chamadas com função, estado e latência fictícia | Consultar a operação do assistente sem acessar prontuários |

## Roteiros para revisão

1. **Tutor com dúvida geral.** Entre como tutor, abra o assistente pelo painel, use um atalho e envie a pergunta. Confira a distinção entre resposta simulada e orientação veterinária.
2. **Tutor registrando cuidado.** Selecione **Rotina do pet**, escolha o pet e envie a mensagem. Confirme a proposta, abra **Meus pets** e confira o histórico daquele animal.
3. **Agenda.** Conclua uma atividade para verificar a mudança de estado e a atualização do contador no início.
4. **Veterinário e gestor.** Abra um paciente, execute a revisão estrutural, volte à entrada e examine a aprovação e as métricas.

No celular, os painéis passam a uma coluna e os destinos continuam visíveis. No teclado, os controles seguem a ordem de leitura e a troca de tela leva o foco ao título. Mensagens de confirmação e resultados usam uma região de status.
