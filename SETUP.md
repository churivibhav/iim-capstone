# Setup

How to get keys, run the demo with Docker Compose, or run it locally for development. For what to do once it's running, see [DEMO.md](DEMO.md).

## 1. Accounts and keys

You need:

- **A LiveKit Cloud project.** It's free at <https://cloud.livekit.io>. From the project settings you need the URL, an API key and its secret, and optionally a development token server ID.
- **A Sarvam API key** from <https://dashboard.sarvam.ai>.

Create the two env files. Neither is committed, because `.gitignore` excludes `.env.*`.

`agent/.env.local`:

```
LIVEKIT_URL=wss://<your-project>.livekit.cloud
LIVEKIT_API_KEY=...
LIVEKIT_API_SECRET=...
SARVAM_API_KEY=...
```

`web/.env.local`:

```
LIVEKIT_URL=wss://<your-project>.livekit.cloud
LIVEKIT_API_KEY=...
LIVEKIT_API_SECRET=...
# optional: use LiveKit Cloud's development token server instead of the bundled /api/token route
LIVEKIT_TOKEN_SERVER_ID=
AGENT_NAME=agent
# used for local development only; Docker Compose overrides it
AGENT_DEPLOYMENT=dev-banking
```

## 2. Run with Docker Compose (recommended)

### Install Docker

- **Windows/WSL:** install [Docker Desktop](https://www.docker.com/products/docker-desktop/), then turn on **Settings → Resources → WSL integration** for your distro. Check that `docker compose version` works inside WSL.
- **macOS/Linux:** Docker Desktop or Docker Engine with the Compose plugin.

### Start

From the repo root:

```bash
python3 scripts/reset_data.py     # fresh demo data
docker compose up --build         # first build takes a few minutes
```

Open <http://localhost:3000>.

### Everyday commands

| Task | Command |
|------|---------|
| Start in the background | `docker compose up -d --build` |
| Follow the agent's logs | `docker compose logs -f agent` |
| Rebuild after editing agent code or prompts | `docker compose up -d --build agent` |
| Rebuild after editing the web app | `docker compose up -d --build web` |
| Stop | `docker compose down` |

### How the containers are set up

- **agent** is built from [agent/Dockerfile](agent/Dockerfile) and runs `src/agent.py start`.
  - It connects out to LiveKit Cloud and Sarvam, so it needs no open ports.
  - It registers under the deployment `compose-banking`, which is set in [docker-compose.yml](docker-compose.yml).
  - The repo's `data/` folder is mounted at `/data`, so changes made during a call show up in `data/*.csv` on the host. Run `python3 scripts/reset_data.py` at any time to reset; no restart is needed.
- **web** is built from [web/Dockerfile](web/Dockerfile), a production Next.js build, and serves on port 3000.
  - It dispatches calls to the `compose-banking` deployment.
  - It sets `ALLOW_LOCAL_TOKEN_ENDPOINT=true` so the bundled `/api/token` route works outside `next dev`. Don't expose this publicly; it issues tokens to anyone who asks.

> Don't run `lk agent dev` at the same time as Docker Compose unless you want two agents. They use different deployments (`dev-banking` and `compose-banking`), so they won't steal each other's calls. However, the web container only talks to the Compose one.

## 3. Local development (without Docker)

Use this when you're changing code and want hot reload.

### Prepare Debian/WSL

```bash
sudo apt update
sudo apt install -y git curl ca-certificates build-essential
```

Work inside the Linux filesystem (for example `~/iim-capstone`), not under `/mnt/c`.

### Install uv and the LiveKit CLI

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
curl -sSL https://get.livekit.io/cli | bash
```

Reopen the terminal and check that `uv --version` and `lk --version` work.

### Install Node.js and pnpm

Install nvm using the [official instructions](https://github.com/nvm-sh/nvm#installing-and-updating), reopen the terminal, then:

```bash
nvm install --lts
nvm use --lts
npm install --global pnpm
```

### Sign in to LiveKit

```bash
lk cloud auth
```

If the browser doesn't open from WSL, use the URL printed in the terminal.

### Run the agent ([agent/](agent/))

```bash
cd agent
uv sync
lk agent dev --deployment dev-banking
```

The `--deployment` flag matters. Without it, `lk agent dev` registers under a random `dev-xxxxxxxx` deployment, and the web app, which targets `AGENT_DEPLOYMENT=dev-banking`, would sit on "Waiting for agent". The CLI doesn't read `LIVEKIT_AGENT_DEPLOYMENT` from `.env.local`, so pass the flag.

### Run the web app ([web/](web/))

In a second terminal:

```bash
cd web
pnpm install
pnpm dev
```

Open <http://localhost:3000>. The browser handles the microphone, so no audio setup is needed inside WSL.

### How the projects were created

For reference:

```bash
lk agent init agent --template agent-starter-python
lk app create --template agent-starter-react --install web
cd agent && uv add "livekit-agents[sarvam]"
```

## 4. Troubleshooting

| Symptom | Likely cause and fix |
|---------|---------------------|
| Web shows **"Waiting for agent"** | The deployment doesn't match. Under Docker, check that `docker compose logs agent` shows the worker registered. Locally, make sure you passed `--deployment dev-banking`. |
| Agent starts, then exits with a missing `SARVAM_API_KEY` or LiveKit credentials | `agent/.env.local` is missing or incomplete. |
| Call works but the dashboard's right side stays empty | Look for `failed to publish` in the agent logs. If there's no warning, try `compress=False` in the `send_text` call in [agent/src/ui_events.py](agent/src/ui_events.py). |
| `PermissionError` writing `data/*.csv` in Docker | The container user doesn't match the owner of `data/`. Run `UID=$(id -u) docker compose up --build`. |
| `docker: command not found` in WSL | Turn on Docker Desktop's WSL integration for your distro, then restart the terminal. |
| `pnpm build` or the web image build is killed (exit code 137) | Out of memory. Give Docker Desktop or WSL more memory, or close other apps. |
