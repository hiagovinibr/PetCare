# Modelo de negócio

## Proposta de valor

O PetCare AI reúne a rotina de cães e gatos em um só lugar. Tutores registram cuidados, acompanham compromissos e fazem perguntas sobre alimentação, hidratação e comportamento. Clínicas e veterinários acompanham os pacientes autorizados, mantêm o prontuário e disponibilizam orientações e documentos ao tutor.

O assistente apoia decisões do dia a dia com respostas educativas e referências veterinárias. O profissional mantém a responsabilidade pela avaliação clínica. A confirmação de um cuidado sugerido e a autorização do acesso à clínica são decisões do tutor.

## Públicos e necessidades

| Público | Necessidade | Valor entregue pelo produto atual |
| --- | --- | --- |
| Tutores de cães e gatos | Saber o que já foi feito, lembrar o próximo cuidado e esclarecer uma dúvida cotidiana | Perfil do pet, histórico, agenda, registro manual e assistente com citações nas dúvidas gerais |
| Veterinários | Encontrar informações autorizadas, registrar o atendimento e encaminhar uma orientação ao tutor | Portal profissional, agenda, prontuário, revisão de rascunhos, publicação de PDF e cópia do prontuário |
| Gestores | Validar profissionais e acompanhar a operação | Fila de aprovação, gestão de clínicas, suspensão de contas e indicadores operacionais da IA |

## Hipóteses para um piloto

- **Entrada pelo tutor.** Uma dúvida sobre alimentação ou comportamento pode trazer o primeiro uso. A hipótese é que parte desses tutores também cadastre o pet e registre um cuidado.
- **Entrada pela clínica.** Indicações durante o atendimento ou após a consulta podem trazer tutores com uma necessidade imediata, como acompanhar um retorno ou receber um documento.
- **Uso recorrente.** Uma agenda consultada com frequência e um histórico acessível podem manter o interesse entre consultas.
- **Receita.** Uma assinatura para clínicas é uma hipótese comercial para validar com entrevistas e um piloto. O valor percebido pode ser avaliado pelo tempo gasto para localizar registros e enviar orientações. Preço, cobrança e condições do plano seguem em aberto.

Um piloto pode observar os dois canais de entrada separadamente. Começar com contas de teste permite conferir cadastro, entrega de e-mail, autorização e recuperação de acesso antes de envolver tutores e profissionais convidados.

## Custos e operação

| Componente | Papel na operação | Base para estimar custo |
| --- | --- | --- |
| Vercel e PostgreSQL | Hospedar a API, o site e os dados | Tráfego, tempo de execução, volume armazenado, anexos e cópias de segurança |
| OpenAI | Responder às dúvidas gerais com pesquisa de fontes | Consultas, tokens, uso de busca e orçamento diário |
| E-mail transacional | Confirmar cadastros e recuperar contas | Envios, reenvios e condições do provedor |
| Atendimento e verificação | Validar cadastros profissionais e apoiar os perfis | Tempo por validação e por chamado |

O orçamento deve ser estimado com o volume observado no piloto. Separe despesas mensais de infraestrutura, consumo por consulta de IA e horas de operação. O [guia de publicação](PUBLICACAO.md) lista os serviços e as configurações necessárias. A [documentação de segurança](SECURITY.md) descreve os controles aplicáveis antes de usar registros clínicos reais.

## Indicadores propostos

| Indicador | Definição para o piloto | Decisão que informa |
| --- | --- | --- |
| Ativação do tutor | Percentual de tutores verificados que criam um pet e registram um cuidado em até sete dias | Onde simplificar o primeiro uso |
| Retorno semanal | Percentual de tutores ativados que voltam a registrar ou consultar a rotina na semana seguinte | Se a rotina gera uso recorrente |
| Valor para a clínica | Tempo para localizar informações e compartilhar uma orientação, comparado ao processo adotado pela própria clínica | Se o portal resolve um problema pelo qual a clínica pagaria |
| Cobertura e custo do assistente | Proporção de dúvidas gerais respondidas com fonte e custo por resposta, acompanhados de falhas e latência | Se a qualidade e o custo permitem ampliar o acesso |
| Entrega de e-mail | Proporção de cadastros concluídos e reenvios solicitados | Se há dificuldades na confirmação de conta |

Os indicadores de produto são critérios de avaliação propostos. A coleta pode começar com contagens agregadas e feedback dos participantes. A instrumentação disponível e os fluxos do produto estão descritos no [PRD](02-prd.md) e no [relatório de verificação](TEST_REPORT.md).
