# iim-capstone
IIM Mumbai Capstone Project

A banking voice demo built on LiveKit Agents, with Sarvam for Indian-language speech. The repo has two parts:

- [agent/](agent/): the Python voice agent (from `agent-starter-python`)
- [web/](web/): the React web interface (from `agent-starter-react`)

## Setup (Debian / WSL)

### 1. Prepare Debian

```bash
sudo apt update
sudo apt install -y git curl ca-certificates build-essential
```

Work inside the Linux filesystem (e.g. `~/iim-capstone`), not under `/mnt/c`.

### 2. Install uv and the LiveKit CLI

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
curl -sSL https://get.livekit.io/cli | bash
```

Close and reopen the terminal, then verify:

```bash
uv --version
lk --version
git --version
```

If a command isn't found, check the installer output for PATH instructions.

### 3. Install Node.js and pnpm

Install nvm by following the [official nvm instructions](https://github.com/nvm-sh/nvm#installing-and-updating), reopen the terminal, then:

```bash
nvm install --lts
nvm use --lts
npm install --global pnpm
node --version
npm --version
pnpm --version
```

### 4. Sign in to LiveKit

```bash
lk cloud auth
```

Follow the prompts to authenticate in the browser and select your LiveKit Cloud project. If the browser doesn't open from WSL, use the URL printed in the terminal.

### 5. Voice agent ([agent/](agent/))

The agent was created with:

```bash
lk agent init agent --template agent-starter-python
```

To run it:

```bash
cd agent
lk agent dev --deployment dev-banking
```

The `--deployment` flag matters. By default `lk agent dev` registers under a random `dev-xxxxxxxx` deployment, and the web app (which targets `AGENT_DEPLOYMENT` in `web/.env.local`, set to `dev-banking`) would never reach it and would sit on "Waiting for agent". The CLI does not read `LIVEKIT_AGENT_DEPLOYMENT` from `.env.local`, so pass the flag. The Agent Console link works either way because it embeds the deployment.

Open the Agent Console link printed in the terminal in your (Windows) browser, start a session, and allow microphone access. You should be able to talk to the general-purpose starter agent. Keep the terminal open while testing; press Ctrl+C to stop.

### 6. Sarvam

From the `agent` directory, install the plugin:

```bash
uv add "livekit-agents[sarvam]"
```

Add your key to `agent/.env.local`:

```
SARVAM_API_KEY=your_sarvam_api_key_here
```

This only prepares the dependency and key. The Python agent must still be modified to use Sarvam for speech recognition and speech generation; adding the key does not switch models. See the Sarvam integration guide in the LiveKit docs.

### 7. Web interface ([web/](web/))

The web app was created with:

```bash
lk app create --template agent-starter-react --install web
```

To run it, in a second terminal:

```bash
cd web
pnpm dev
```

Make sure `web/.env.local` contains `AGENT_NAME="agent"` and `AGENT_DEPLOYMENT="dev-banking"` (it must match the `--deployment` value above). Once the agent is deployed to LiveKit Cloud, unset `AGENT_DEPLOYMENT` so the web app targets production.

Open <http://localhost:3000> in your browser. Keep this terminal running, and make sure `lk agent dev` is also running in the first terminal. Start a session and allow microphone access. The browser handles the microphone, so no microphone configuration is needed inside Debian.

## Roadmap

1. Configure Sarvam for Hindi, Marathi, and Gujarati.
2. Add the language selector and banking dashboard.
3. Create a SQLite database with fictional customer and card records.
4. Implement the card, address, replacement, forms, and internet-banking request tools.
5. Add RBI question answering with links to official sources.
