# Publicar o PetCare AI

O projeto usa GitHub para o código, Vercel para a interface e a API FastAPI e Neon para o banco PostgreSQL. Cadastro e recuperação de senha usam e-mail transacional. O assistente usa uma chave da OpenAI no servidor. O GitHub Pages hospeda arquivos estáticos. Para usar Pages na interface, seria preciso hospedar a API em outro serviço e adaptar a configuração de login e origem do navegador. [Vercel e FastAPI](https://vercel.com/docs/frameworks/backend/fastapi) · [GitHub Pages](https://docs.github.com/en/pages/getting-started-with-github-pages/what-is-github-pages)

## 1. Envie o código ao GitHub

1. Crie um repositório privado vazio no GitHub e instale Git, se ainda for preciso.
2. Abra o PowerShell na pasta que contém `app.py` e `requirements.txt`. Se ainda não houver repositório Git, use os comandos abaixo. Troque `SEU-USUARIO` pelo seu usuário. Em um repositório já configurado, use a branch e o remoto existentes.

```powershell
git init -b main
git status --short
git add .
git status --short
git commit -m "Prepare PetCare AI para publicação"
git remote add origin https://github.com/SEU-USUARIO/petcare-ai.git
git push -u origin main
```

Confira no segundo `git status` se ficaram de fora credenciais, `.env` e bancos locais. O projeto inclui `.gitignore` e `.vercelignore` para esses arquivos. [Criar repositório no GitHub](https://docs.github.com/en/repositories/creating-and-managing-repositories/creating-a-new-repository)

## 2. Crie o banco no Neon

1. No Neon Console, crie um projeto PostgreSQL. Escolha uma região próxima à região onde a função da Vercel será executada.
2. Em **Connect**, selecione o banco e a role do projeto. Ative **Connection pooling** e copie a URL inteira com TLS. O host da conexão com pool inclui `-pooler`.
3. Use essa URL em `DATABASE_URL` na Vercel. Para os comandos administrativos abaixo, use uma URL direta do mesmo banco, obtida com o pool desativado. O backend também aplica as migrações na inicialização. [Neon com Vercel](https://neon.com/docs/guides/vercel-manual) · [Connection pooling](https://neon.com/docs/connect/connection-pooling)

## 3. Configure e-mail e IA

- **E-mail pelo Resend.** Adicione um domínio que você controla e publique os registros DNS solicitados. Depois da verificação, crie uma chave de envio e escolha um remetente desse domínio, como `PetCare <conta@seu-dominio.com.br>`. Se já tiver SMTP transacional, pode usá-lo com STARTTLS na porta 587. [Domínios no Resend](https://resend.com/docs/dashboard/domains/introduction) · [Envio de e-mail na Vercel](https://vercel.com/kb/guide/sending-emails-from-an-application-on-vercel)
- **IA pela OpenAI.** Crie uma chave em um projeto da API com faturamento ou créditos configurados. O padrão é `gpt-5.4-mini` com busca na web. Se quiser trocar de modelo, escolha um que suporte a Responses API, busca na web e nível de raciocínio `low`. [Configurar a API da OpenAI](https://developers.openai.com/api/docs/quickstart) · [Busca na web](https://developers.openai.com/api/docs/guides/tools-web-search)

## 4. Importe o projeto na Vercel

1. Em **Add New → Project**, importe o repositório do GitHub. Se o repositório contém a pasta `petcare-ai` com o código, selecione essa pasta em **Root Directory**. Se os arquivos já estão na raiz, mantenha a configuração padrão.
2. Use o preset FastAPI detectado pela Vercel. Mantenha os comandos de build e o diretório de saída padrão. O projeto usa `app.py` como entrada e inclui `.python-version`.
3. Configure as variáveis de **Production** antes de publicar. Marque as credenciais como secretas no painel.

| Variável | Valor |
| --- | --- |
| `PETCARE_ENV` | `production` |
| `DATABASE_URL` | URL PostgreSQL com pool e TLS copiada do Neon |
| `RESEND_API_KEY` | Chave de envio, se usar Resend |
| `SMTP_FROM` | Remetente autorizado no provedor de e-mail |
| `SMTP_HOST`, `SMTP_PORT`, `SMTP_USER`, `SMTP_PASSWORD` | Use com SMTP. A porta padrão é `587` |
| `OPENAI_API_KEY` | Chave do projeto na OpenAI |
| `OPENAI_MODEL` | Opcional, com padrão `gpt-5.4-mini` |
| `AI_DAILY_LIMIT` | Opcional, com padrão de 300 consultas por janela de 24 horas para o projeto e até 30 por tutor |
| `PETCARE_ORIGIN` | Opcional. Origem canônica completa, por exemplo `https://petcare.exemplo.com.br`, sem caminho. Se definir, use esse endereço para acessar o site. |

4. Selecione **Deploy**. Depois de alterar variáveis, faça um **Redeploy** para a mudança entrar em vigor. Para usar Preview, dê a esse ambiente um banco separado e configure as variáveis dele. [Variáveis na Vercel](https://vercel.com/docs/environment-variables) · [Python na Vercel](https://vercel.com/docs/functions/runtimes/python)

## 5. Crie a conta de administração

No computador, abra PowerShell na pasta do projeto e configure o Python e as dependências do [README](../README.md). Para usar a URL direta temporariamente no processo sem mostrá-la na tela:

```powershell
$petcareDb = Read-Host 'Cole a URL direta do Neon' -AsSecureString
$env:DATABASE_URL = [System.Net.NetworkCredential]::new('', $petcareDb).Password
.\.venv\Scripts\python.exe manage.py init-db
```

Se já houver dados reais em `data/petcare.sqlite3`, pare as gravações no site local, faça backup e rode a importação antes de criar usuários no PostgreSQL. As sessões antigas expiram na troca. A rotina rejeita bases de demonstração e destinos com dados.

```powershell
.\.venv\Scripts\python.exe manage.py import-sqlite --source .\data\petcare.sqlite3
```

Crie a conta do gestor com seu e-mail, se ela ainda não existir. O terminal solicita a senha. Ao terminar, limpe a variável temporária.

```powershell
.\.venv\Scripts\python.exe manage.py create-admin --name "Gestor PetCare" --email gestor@seu-dominio.com.br
Remove-Item Env:DATABASE_URL
Remove-Variable petcareDb
```

Entre na conta e configure a autenticação em duas etapas em um aplicativo autenticador. Em **Verificações**, confira a inscrição e o vínculo com a clínica antes de aprovar o acesso profissional.

## 6. Confira a publicação

1. Crie uma conta tutor com seu e-mail, confirme o código recebido e entre. Teste o reenvio da confirmação e a opção **Esqueci minha senha**.
2. Cadastre um pet, registre um cuidado e crie um item na agenda. Saia da conta, entre de novo e confira se os dados aparecem. Depois de um redeploy, confira de novo.
3. Em **Assistente IA → Dúvidas gerais**, pergunte *“Posso oferecer morango ao meu cachorro?”* e depois *“E se for congelado?”*. Confira se as fontes aparecem e abrem. Use **Rotina do pet** para testar *“Dei banho ontem”* e confirme o registro.
4. Com contas de teste, exercite o cadastro profissional, a aprovação pelo gestor, a autorização do tutor, o envio de um PDF (até 3 MB na Vercel) e a exportação de prontuário. Antes de receber registros clínicos reais, revise os pontos de [segurança do projeto](SECURITY.md).

Se a página abre e o cadastro falha, confira o domínio remetente e os registros de envio no provedor de e-mail. Se a API retorna erro de início, confira `DATABASE_URL` e os **Runtime Logs** na Vercel. Se só as perguntas gerais estiverem indisponíveis, confira a chave, o acesso ao modelo, os limites da API e a página de observabilidade do gestor.
