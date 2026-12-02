# StudyBuddy servidor (seu próprio servidor, com botões)

[English](studybuddy-server.md)

O mesmo e-mail diário do [modo lite](studybuddy-lite.pt-BR.md), com três
botões em cada card:

- **✅ Sabia**: o intervalo cresce 2,5× (o card volta com menos frequência).
- **🔁 Esqueci**: o intervalo volta para 1 dia.
- **🚫 Parar**: uma última aparição em 30 dias, depois o card se aposenta.

Sem clique, o intervalo cresce 1,5×. Vale o último clique, então dá pra
mudar de ideia.

Os botões aparecem em português com `STUDYBUDDY_LANG=pt`.

## O que você precisa

- Um servidor Linux pequeno com Docker e Docker Compose (qualquer VPS; 512 MB
  de RAM sobram).
- Um domínio ou subdomínio apontando pra ele (um registro A, por exemplo
  `study.example.com`). O Caddy obtém o certificado HTTPS sozinho. As portas
  80 e 443 precisam estar acessíveis.
- O seu vault num repositório **privado** no GitHub.
- Credenciais de SMTP (veja o modo lite para senhas de app do Gmail).

## Instalar

No servidor:

```bash
git clone https://github.com/EnzoBonomi01/second-brain-kit.git
cd second-brain-kit/studybuddy/deploy
cp .env.example .env
```

1. **Acesso ao vault, só leitura.** Crie um par de chaves só pra isso:

   ```bash
   mkdir -p keys data/db
   ssh-keygen -t ed25519 -N "" -f keys/vault_deploy -C studybuddy
   ssh-keyscan github.com > keys/known_hosts
   ```

   No GitHub, no repositório do vault: Settings > Deploy keys > Add deploy
   key, cole `keys/vault_deploy.pub` e deixe "Allow write access"
   **desligado**. O StudyBuddy clona com `--filter=blob:none` e baixa só o
   `Recall/`: nenhuma outra nota chega ao servidor.

2. **Configurações.** Edite o `.env` (cada campo está explicado lá dentro).
   Gere a chave de assinatura com
   `python3 -c "import secrets; print(secrets.token_urlsafe(32))"`.
   Depois crie o `web.env` só com `SECRET_KEY` (o mesmo valor),
   `PUBLIC_BASE_URL`, `TZ_NAME` e `STUDYBUDDY_LANG`. O container exposto à
   internet nunca vê a sua senha de SMTP nem a chave do vault.

3. **Permissões.**

   ```bash
   chmod 600 .env web.env
   sudo chown -R 10001:10001 keys data
   sudo chmod 700 keys data
   ```

4. **Subir.**

   ```bash
   docker compose up -d --build
   docker compose exec scheduler python -m studybuddy sync
   docker compose exec scheduler python -m studybuddy send-test
   ```

   O `send-test` manda uma prévia pra sua caixa (os botões dela não
   funcionam e nada é salvo). O e-mail de verdade sai todo dia no horário de
   `SEND_AT`. Se o servidor estava fora do ar nesse horário, ele compensa uma
   vez quando volta.

## Atualizar

```bash
cd second-brain-kit && git pull
cd studybuddy/deploy && docker compose up -d --build
```

## Comandos úteis

```bash
docker compose logs -f scheduler
docker compose exec scheduler python -m studybuddy status
docker compose exec scheduler python -m studybuddy preview --out /tmp/p.html
```

## Já tem um proxy reverso?

Apague o serviço `caddy` do `compose.yaml`, publique o container web
(`ports: ["8081:8081"]`) e aponte o seu proxy pra ele. Alguns painéis de
hospedagem se conectam à porta por TLS sem checar o certificado; pra esses,
defina `WEB_TLS: self-signed` no serviço web e troque o healthcheck dele
para https.

## Modelo de segurança

- O container `web` só responde aos cliques nos botões. Ele recebe a chave
  de assinatura e o banco de dados, mais nada, e não fica publicado no host.
- O container `scheduler` não tem porta aberta. Ele guarda a senha de SMTP e
  a chave do vault, que é só leitura.
- Os dois rodam com um usuário sem privilégios, sistema de arquivos só
  leitura e nenhuma capability do Linux.
- Cada arquivo de recall é validado; um arquivo ruim é pulado com um alerta.
  Os alertas nunca incluem caminhos de arquivo nem texto de card.
- Os links dos botões são assinados (HMAC) por card mostrado, e o app se
  recusa a subir com uma `SECRET_KEY` fraca.
