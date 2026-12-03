---
theme: penguin
colorSchema: light
layout: intro
title: Sahyadri Bank - Multilingual Voice Customer Service
info: |
  IIM Mumbai capstone project. A voice agent for banking customer service in
  English, Hindi, Marathi and Gujarati, built with LiveKit and Sarvam AI.
transition: slide-left
mdc: true
exportFilename: sahyadri-bank-demo
---

# Sahyadri Bank

## Multilingual Voice Customer Service

Banking support that speaks English, Hindi, Marathi and Gujarati

<div class="pt-8 text-sm opacity-70">
IIM Mumbai Capstone · built with LiveKit and Sarvam AI
</div>

<!--
Open with the one-line pitch: a customer phones the bank, speaks in their own language, and an AI agent resolves the request while the audience watches every step on a dashboard.
-->

---

# The business problem

<div class="grid grid-cols-2 gap-8 pt-4">
<div>

### Customers
- Many customers are most comfortable in their own language, not English
- Phone banking is often English-first menus, or long waits for an agent who speaks their language
- Urgent calls, like a lost card, are the ones where friction hurts most

</div>
<div>

### The bank
- Call centres are expensive to staff in every language, around the clock
- Routine requests (block a card, change an address, check a balance) take most of the call volume
- Agents must follow the same identity checks every time

</div>
</div>

<div class="mt-8 p-4 rounded bg-blue-500 bg-opacity-10 text-center">
Can a voice agent handle routine requests safely, in the customer's own language?
</div>

---

# What we built

A voice agent, **Priya**, that answers calls for a fictional bank, **Sahyadri Bank**.

```mermaid {scale: 0.85}
mindmap
  root((Priya))
    Languages
      English
      Hindi
      Marathi
      Gujarati
      Switches mid call
    Verifies the caller
      Last 4 digits of account
      Date of birth
    Handles requests
      Block a lost card
      Issue a replacement
      Confirm or change address
      Account balance
      Recent transactions
    Shows its work
      Live customer record
      Activity log
```

---

# A call, step by step (1/2): verify and block

```mermaid {scale: 0.5}
sequenceDiagram
    actor C as Customer
    participant P as Priya (agent)
    participant D as Bank data
    C->>P: "There are payments on my card I didn't make"
    P->>C: Asks for account digits and date of birth
    C->>P: "1234, 01 Jan 2000"
    P->>D: verify customer, list cards, get transactions
    P->>C: Reads the suspicious foreign charges
    C->>P: "Block that card"
    P->>C: Repeats the card, asks for a yes
    C->>P: "Yes"
    P->>D: block card 7890
    P->>C: "Your card is blocked. Would you like a new one?"
```

---

# A call, step by step (2/2): replace and update address

```mermaid {scale: 0.5}
sequenceDiagram
    actor C as Customer
    participant P as Priya (agent)
    participant D as Bank data
    C->>P: "Yes, send me a new card"
    P->>D: get mailing address
    P->>C: Reads the address on file, asks if it is correct
    C->>P: "No, I've moved. The new address is ..."
    P->>C: Reads the new address back, asks for a yes
    C->>P: "Yes, correct"
    P->>D: update address, issue replacement card
    P->>C: "Your new card arrives in 5 to 7 working days"
    P->>D: get balance (if asked)
```

---
layout: two-cols
---

# The live dashboard

**Left: the call**
- Live transcript, language badge
- Mute, type, hang up

**Right, top: customer record**
- Appears after verification
- Red when a card is blocked; flashes on changes

**Right, bottom: activity log**
- Every action: started, then ok or error, with time

::right::

<div class="pl-6 pt-10 grid grid-cols-5 gap-2 text-xs leading-snug">
  <div class="col-span-2 border-2 border-gray-300 rounded p-3 h-64 flex flex-col justify-between">
    <div>
      <div class="font-bold text-sm">Priya</div>
      <div class="opacity-70">Connected</div>
      <div class="inline-block mt-1 px-2 rounded bg-teal-100">Marathi</div>
    </div>
    <div class="opacity-60 italic">live transcript ...</div>
    <div class="opacity-70">mic · type · hang up</div>
  </div>
  <div class="col-span-3 flex flex-col gap-2">
    <div class="border-2 border-gray-300 rounded p-3">
      <div class="font-bold text-sm">Customer record</div>
      <div>Rahul Deshmukh · ••••4821</div>
      <div>Visa 4417 <span class="px-1 rounded bg-red-100 text-red-700">BLOCKED</span></div>
      <div>RuPay 9032 <span class="px-1 rounded bg-green-100 text-green-700">ACTIVE</span></div>
      <div>Visa 7513 <span class="px-1 rounded bg-blue-100 text-blue-700">NEW</span></div>
    </div>
    <div class="border-2 border-gray-300 rounded p-3 flex-1 font-mono">
      <div class="font-bold text-sm font-sans">Activity</div>
      <div><span class="text-green-600">ok</span> block_credit_card</div>
      <div><span class="text-green-600">ok</span> issue_replacement_card</div>
    </div>
  </div>
</div>

---

# How it works

```mermaid {scale: 0.5}
flowchart LR
    U([Customer<br/>browser + mic]) <-->|audio| R{{LiveKit<br/>Cloud room}}
    R <-->|audio| A
    subgraph A[Voice agent]
        direction LR
        STT[Sarvam<br/>Speech-to-Text] --> LLM[LLM + Tools]
        LLM -->|response| TTS[Sarvam<br/>Text-to-Speech]
        LLM <--> DB[(CSV bank data)]
    end
    A -.->|bank.events| W[Web dashboard]
    R <-->|transcript| W
```

<div class="text-sm">

1. Speech is transcribed and the **spoken language is detected** on every turn
2. The LLM chooses a **tool** (verify, block card, balance...) that reads or writes the data
3. The reply is spoken back in the customer's language
4. Each tool call is also sent to the dashboard as a live event

</div>

---

# Speaking the customer's language

```mermaid {scale: 0.6}
flowchart LR
    S[Customer speaks] --> T[Sarvam STT<br/>transcribes and<br/>detects language]
    T --> Q{Changed?<br/>en hi mr gu}
    Q -->|yes| V[Switch Sarvam<br/>voice language]
    Q -->|no| L
    V --> L[LLM replies in the<br/>same language]
    L --> O[Customer hears<br/>the reply]
```

<v-clicks>

- No language menu: the customer just speaks
- A customer who switches language mid-call gets the answer in the new language
- Hindi and Marathi replies are written in Devanagari, Gujarati in Gujarati script, so the voice pronounces them correctly
- Amounts are written as digits (₹1,84,520.75), which the voice reads in each language

</v-clicks>

---

# Safe by design: code owns the rules

The LLM talks. **Ordinary code decides what is allowed.**

```mermaid {scale: 0.7}
stateDiagram-v2
    direction LR
    [*] --> Unverified
    Unverified --> Verified: digits + DOB match
    Unverified --> Locked: 3 failures
```

```mermaid {scale: 0.7}
stateDiagram-v2
    direction LR
    [*] --> active
    active --> blocked: customer confirms
    blocked --> replaced: new card issued
```

- Every tool refuses to run until the caller is verified, even if the model tries
- A card can only be replaced after it is blocked
- The agent must read back and get a yes before blocking a card or changing an address
- The dashboard never receives the date of birth or full account number

---

# The technology stack

<div class="text-sm">

| Layer | Technology | Why |
|-------|------------|-----|
| Real-time voice | **LiveKit Agents** (Python), LiveKit Cloud | Audio, turn-taking, interruptions |
| Speech to text | **Sarvam** `saaras:v4` | Built for Indian languages, detects the language |
| Text to speech | **Sarvam** `bulbul:v3` | Natural Indian-language voices |
| LLM and tools | `gpt-4.1-mini` via LiveKit Inference | Reliable tool calling |
| Dashboard | **Next.js**, React, Tailwind | Live view; updates arrive over LiveKit text streams |
| Bank database | **CSV files** | Easy to open and show changes in a demo |
| Packaging | **Docker Compose** | One command to run everything |

</div>

---
layout: two-cols
---

# How it is built

```mermaid {scale: 0.55}
flowchart LR
    subgraph agent[agent/ - Python]
        direction TB
        A1[agent.py<br/>pipeline, tools,<br/>language switching]
        A2[bank_db.py<br/>CSV database]
        A3[ui_events.py<br/>dashboard events]
        A4[prompts/<br/>Markdown files]
    end
    subgraph data[data/]
        direction TB
        D1[seed/<br/>original data]
        D2[working CSVs]
    end
    subgraph web[web/ - Next.js]
        direction TB
        W1[components/bank/<br/>call, record, activity]
        W2[useBankEvents hook]
    end
    A2 --- D2
    A3 -.-> W2
```

::right::

<div class="pl-6 pt-16">

- **8 tools** the model can call: verify, list cards, block card, replacement, get and update address, balance, transactions
- **Prompts live in Markdown files** (persona, language, output rules, call flow, guardrails), so they are easy to review and edit

</div>

---

# How we kept it reliable

<div class="grid grid-cols-2 gap-8">
<div>

### Built in layers
1. Dummy bank data and a small database layer, tested on its own
2. The voice agent with tools, then language switching
3. The dashboard, driven by events from the tools
4. Balance enquiry, prompts split into files, Docker packaging

</div>
<div>

### Tested at three levels
- **Unit tests** (pytest): database, masking, rupee formatting
- **Behaviour test**: the agent will not block a card before verification
- **Conversation checks**: manual runs with the LiveKit debugger, plus 6 simulation scenarios across the four languages (written, not yet run)

</div>
</div>

---

# Running it

```bash
python3 scripts/reset_data.py     # restore the demo data
docker compose up --build         # starts the agent and the web dashboard
```

Open <http://localhost:3000>, click **Start call**, and speak.

```mermaid {scale: 0.8}
flowchart LR
    DC[docker compose up] --> AG[agent container<br/>joins LiveKit Cloud]
    DC --> WB[web container<br/>port 3000]
    AG --- DATA[(data/ folder<br/>mounted from the host)]
```

Changes made during a call appear in `data/*.csv` on the host, so they can be shown live.

---

# Limits and what's next

<div class="grid grid-cols-2 gap-8">
<div>

### Honest limits
- The bank data is fictional and kept in plain CSV files
- Gujarati and Marathi phrasing from the chosen LLM can sound stiff
- Only text and voice in the browser, no phone line yet
- Not a production banking system: it has no real security review or audit trail

</div>
<div>

### Next steps
- Answer RBI rules and policy questions with links to official sources
- Add forms and internet-banking requests
- Connect to a phone line (telephony)
- Try larger models for better Marathi and Gujarati

</div>
</div>

---
layout: intro
---

# Thank you

Questions?

<div class="pt-6 text-sm opacity-70">
Code, setup and demo guide are in the repository: README.md, SETUP.md, DEMO.md
</div>
