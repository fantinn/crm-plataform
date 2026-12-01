# Deploy no Railway + Supabase

Arquitetura: 2 serviços Railway (builds Docker do próprio repo) + Postgres no Supabase.
Sem dependência da máquina local — os túneis Cloudflare e o Postgres portátil ficam só para dev.

## 1. Supabase (banco)

1. Criar projeto em https://supabase.com (free tier).
2. Em **Project Settings → Database → Connection string**, usar o **Session pooler**
   (porta 5432, host `aws-0-<regiao>.pooler.supabase.com`) — o endpoint direto é IPv6-only
   e o Railway não alcança.
3. Anotar: host do pooler, user `postgres.<project-ref>`, senha do banco, db `postgres`.

## 2. Railway — serviço `api`

1. New Project → Deploy from GitHub repo → `fantinn/crm-plataform`.
2. Settings → Build: **Dockerfile**, path `deploy/docker/Dockerfile.api` (o último stage
   já é o de produção `api`; não precisa de target).
3. Variables:

   ```
   POSTGRES_HOST=aws-0-<regiao>.pooler.supabase.com
   POSTGRES_PORT=5432
   POSTGRES_USER=postgres.<project-ref>
   POSTGRES_PASSWORD=<senha do banco>
   POSTGRES_DB=postgres
   POSTGRES_SSL_MODE=require
   ```

   (`env.db` monta o `DATABASE_URL` a partir dessas partes; não definir `DATABASE_URL`.)

4. Start command (Settings → Deploy), para migrar o schema a cada boot — idempotente:

   ```
   sh -c "uv run --frozen --no-dev --no-sync python -m cli pre-start && exec uv run --frozen --no-dev --no-sync --directory apps/api uvicorn api.main:app --host 0.0.0.0 --port $PORT --proxy-headers --timeout-graceful-shutdown 20"
   ```

5. Networking → Generate Domain → anotar `https://<api>.up.railway.app`.
6. Depois do deploy, validar: `https://<api>.up.railway.app/api/health/live` → 200.

## 3. Railway — serviço `web`

1. Mesmo repo, segundo serviço. Build: Dockerfile `deploy/docker/Dockerfile.web`.
2. Variables:

   ```
   VITE_API_URL=https://<api>.up.railway.app
   APP_NAME=CRM
   ```

   `VITE_API_URL` é build arg (o Dockerfile declara `ARG VITE_API_URL`); variáveis do
   serviço são injetadas como build args no build Docker do Railway.

3. Start command: o CMD da imagem já serve (`node .output/server/index.mjs`).
4. Generate Domain → anotar `https://<web>.up.railway.app`.

## 4. CORS

Na variável `CORS_ORIGIN` do serviço `api`, colocar a origem do web (aceita lista
separada por vírgula):

```
CORS_ORIGIN=https://<web>.up.railway.app
```

Redepploy/restart do `api` após setar.

## 5. Dados

O schema sobe vazio. Para trazer os clientes/compromissos locais, exportar do Postgres
local e importar no Supabase (Dashboard → SQL Editor, ou `pg_dump`/`psql`).

## Notas

- Sem IA por ora: o módulo `worker`/workflows não é deployado. O bridge local
  (`whatsapp-crm-bridge`) pode apontar `API_URL` para `https://<api>.up.railway.app`
  quando o PC estiver ligado.
- Custos: Railway ~US$5/mês por serviço ( hobby ) + Supabase free.
- O workflow `.github/workflows/deploy.yml` continua mirando Mistral Apps; sem
  `MISTRAL_API_KEY` ele é pulado — não conflita com o Railway.
