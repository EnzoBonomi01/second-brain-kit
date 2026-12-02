# StudyBuddy lite (GitHub Actions, sem servidor)

[English](studybuddy-lite.md)

Todo dia, uma execução do GitHub Actions no repositório privado do seu vault
lê o `Recall/`, escolhe os cards do dia por repetição espaçada e manda pra
você por e-mail. Sem servidor, sem domínio, nada pra manter rodando.

O que você perde em relação ao modo servidor: o e-mail não tem botões. Um
card que você não avalia volta num intervalo que cresce sozinho (1 dia,
depois 1,5× mais a cada vez, até 180 dias). Funciona bem como lembrete
diário; pra controlar card a card, use o [modo servidor](studybuddy-server.pt-BR.md).

## O que você precisa

- O vault num repositório **privado** no GitHub (o `/setup` faz isso).
- Uma conta de e-mail que envie por SMTP. Com Gmail: ative a verificação em
  duas etapas e crie uma senha de app em myaccount.google.com > Segurança >
  Senhas de app. Mandar do seu Gmail para o mesmo Gmail é o jeito mais
  simples.

## Ligar

1. Confira se `.github/workflows/studybuddy-lite.yml` e a pasta `studybuddy/`
   estão no seu vault, e dê push.
2. No seu repositório no GitHub: Settings > Secrets and variables > Actions.
   - **Secrets** (você mesmo digita; o Claude nunca deve digitar):
     - `SMTP_USER`: o endereço que envia, por exemplo voce@gmail.com
     - `SMTP_PASSWORD`: a senha de app
     - `MAIL_TO`: pra onde vai o e-mail (pode ser o mesmo endereço)
   - **Variables**:
     - `STUDYBUDDY_MODE` = `lite` (o interruptor; sem ele o workflow não faz nada)
     - `TZ_NAME` = seu fuso horário, por exemplo `America/Sao_Paulo`
     - `STUDYBUDDY_LANG` = `en` ou `pt` (idioma da interface do e-mail; os cards mantêm o idioma deles)

   Com o GitHub CLI, na pasta do vault, o mesmo fica
   `gh secret set SMTP_PASSWORD` (ele pede o valor) e
   `gh variable set STUDYBUDDY_MODE --body lite`.
3. Defina o horário do envio. O `/setup` faz isso por você; pra mudar à mão,
   edite a linha `cron` do workflow (`minuto hora * * *`, sempre em UTC). Por
   exemplo, 07:30 em UTC-3 é 10:30 UTC, então `30 10 * * *`. Fusos com
   horário de verão deslocam o envio em uma hora quando o relógio muda.
4. Teste: aba Actions > "StudyBuddy (lite)" > Run workflow. O e-mail deve
   chegar em até um minuto. Rodar de novo no mesmo dia não manda nada: no
   máximo um e-mail por dia.

## Variáveis opcionais

| Variável | Padrão | O que faz |
|---|---|---|
| `CARDS_PER_EMAIL` | 5 | Cards por e-mail |
| `MAX_NEW_PER_EMAIL` | 2 | Cards novos por e-mail (aumente pra vencer um acúmulo mais rápido) |
| `MAX_PER_DOMAIN` | 2 | Cards do mesmo domínio por e-mail |
| `CONTENT_DENYLIST` | nenhum | Regex; cards que casarem nunca são enviados (rede de segurança para `sanitize_terms`) |
| `VAULT_WEB_BASE` | nenhum | Por exemplo `https://github.com/voce/vault/blob/main/`, liga cada card à nota dele |
| `SMTP_HOST` / `SMTP_PORT` | smtp.gmail.com / 587 | Para outros provedores |

## Como ele guarda o estado

A agenda (qual card vence quando) é um pequeno arquivo SQLite num branch
chamado `studybuddy-state`. Cada execução substitui esse branch por um único
commit, então o repositório não cresce. O texto dos cards nunca fica lá: é
lido de novo do `Recall/` a cada execução. Apagar o branch zera a agenda.

## Custos e limites

Uma execução leva bem menos de um minuto. Um repositório privado no plano
gratuito do GitHub inclui 2.000 minutos de Actions por mês, então uma
execução diária usa poucos por cento disso. O GitHub pode começar execuções
agendadas alguns minutos atrasado, e pausa workflows agendados em
repositórios sem atividade por 60 dias (os syncs diários do vault contam
como atividade).

## Problemas

- Nenhum e-mail e a execução está verde: confira se `STUDYBUDDY_MODE` é
  exatamente `lite`, e procure "nothing to send" no log da execução.
- Execução vermelha: o log diz o motivo. Problemas em arquivos de recall
  isolados são pulados e avisados num e-mail de alerta, sem impedir o envio.
