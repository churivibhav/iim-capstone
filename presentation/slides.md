---
theme: penguin
colorSchema: light
layout: intro
title: Sahyadri Bank - Multilingual Voice Customer Service
info: |
  IIM Mumbai capstone project. A voice agent for banking customer service in
  English and 10 Indian languages, built with LiveKit and Sarvam AI.
transition: slide-left
mdc: true
exportFilename: sahyadri-bank-demo
---

# Sahyadri Bank

## Multilingual Voice Customer Service

Banking support that speaks English and 10 Indian languages

<img src="/iim-mumbai-logo.jpeg" alt="IIM Mumbai" class="mt-8 mx-auto" style="height: 4.5rem; width: auto;" />

<div class="pt-4 text-sm opacity-70">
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
- Simple questions (FD rates, documents to open an account) shouldn't need an identity check

</div>
<div>

### The bank
- Call centres are expensive to staff in every language, around the clock
- Routine requests (block a card, change an address, check a balance) take most of the call volume
- Agents must follow the same identity checks every time, and a stronger one when the call isn't from the registered mobile
- What automation can't handle must reach a person smoothly

</div>
</div>

<div class="mt-6 p-4 rounded bg-blue-500 bg-opacity-10 text-center">
Can a voice agent handle routine requests safely, in the customer's own language?
</div>

---

# What we built

A voice agent, **Priya**, that answers calls for a fictional bank, **Sahyadri Bank**.

```mermaid {scale: 0.68}
mindmap
  root((Priya))
    Languages
      English
      10 Indian languages
      Switches mid call
    Verifies the caller
      Account digits and DOB
      OTP if not the registered mobile
      3 failures, call ends
    Handles requests
      Block and replace a card
      Confirm or change address
      Balance and transactions
      FD rates, no ID needed
      Account opening documents
    Hands over
      Human Service Agent
      New voice, same context
    Shows its work
      Live customer record
      Activity log
```

---

# A call, step by step (1/2): verify and block

<div class="text-sm opacity-70 -mt-2 mb-2">Calling from the registered mobile, so no OTP is needed</div>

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

# Who's calling? Caller ID and OTP

```mermaid {scale: 0.5}
flowchart LR
    N([Call from<br/>a number]) --> V[Account digits<br/>+ date of birth]
    V -->|no match| F
    V -->|match| R{Registered<br/>mobile?}
    R -->|yes| OK([Verified])
    R -->|no| S[OTP sent by SMS<br/>to registered mobile]
    S --> Q[Caller reads<br/>the OTP out]
    Q -->|match| OK
    Q -->|wrong| F{3 failures?}
    F -->|no, try again| V
    F -->|yes| E([Polite message,<br/>call ends])
```

<v-clicks>

<div class="text-sm">

- The calling number works like caller ID: the registered mobile is a trusted channel, any other number needs an OTP
- In the demo the SMS appears on screen, on the right of the dashboard
- The agent never says the OTP itself; it only checks what the caller reads out
- Three failures at either step: the agent explains it can't proceed, suggests a branch visit, and hangs up

</div>

</v-clicks>

<!--
Demo: start a call from Rahul's registered mobile (no OTP), then from any other number to show the SMS panel. Give a wrong OTP three times to show the call ending.
-->

---

# When Priya can't help: handover

```mermaid {scale: 0.42}
sequenceDiagram
    actor C as Customer
    participant P as Priya (agent)
    participant H as Human Service Agent
    C->>P: "I want to apply for a home loan"
    P->>P: Not one of her tools: transfer
    P->>C: "Please stay on the line..." (in the caller's language)
    Note over P,H: Hold, then a different voice picks up
    H->>C: Greets the caller by name, already knows the request
    C->>H: Shares the loan details
    H->>C: Raises service request SR123456, callback in 2 working days
```

<v-clicks>

<div class="text-sm">

- Triggered by banking requests no tool covers (loans, cheque books, disputes, complaints) or when the caller asks for a person
- The conversation and verification carry over: no repeating, no re-verifying
- Questions outside banking are declined, never transferred
- In this demo the Human Service Agent is simulated by AI with a different voice

</div>

</v-clicks>

<!--
Demo: after verifying, ask for a home loan. Point out the hold message, the voice change and the "Transferred to Human Service Agent" label on the dashboard.
-->

---

# Help without verification

<div class="grid grid-cols-2 gap-8 pt-4">
<div>

### Fixed deposit rates
- The agent asks for the tenure if the caller hasn't said it
- "One and a half years" → the matching band from **15 tenure bands** (7 days to 10 years)
- Gives the general rate, the senior citizen rate (+0.5%) and the best rate on offer

</div>
<div>

### Documents to open an account
- One identity proof (Aadhaar, PAN, passport, driving licence, voter ID)
- One address proof (Aadhaar, passport, utility bill, bank statement...)
- Two photographs, PAN or Form 60
- Summarised briefly, with detail on request

</div>
</div>

<div class="mt-6 text-sm opacity-70">
Both come from reference CSV files, so the bank can update them without touching code. FD rates follow HDFC Bank's tenure bands; the numbers are illustrative.
</div>

<!--
Demo: without verifying, ask "What's the FD rate?" in Tamil or Hindi, then ask for the documents to open a savings account. Neither asks for an identity check.
-->

---
layout: two-cols
---

# The live dashboard

**Left: the call**
- Agent name, live transcript, language badge
- Caller number, masked, with an unmask button
- "Transferred" label after a handover

**Right: SMS, customer record, activity**
- SMS panel shows the OTP, only for unregistered numbers
- Record appears after verification, with customer ID
- Red when a card is blocked; flashes on changes
- Every action: started, then ok or error, with time

::right::

<div class="pl-6 pt-8 grid grid-cols-5 gap-2 text-xs leading-snug">
  <div class="col-span-2 border-2 border-gray-300 rounded p-3 h-72 flex flex-col justify-between">
    <div>
      <div class="font-bold text-sm">Priya</div>
      <div class="opacity-70">Connected</div>
      <div class="font-mono mt-1">+91 ••••••2345 👁</div>
      <div class="inline-block mt-1 px-2 rounded bg-teal-100">Marathi</div>
    </div>
    <div class="opacity-60 italic">live transcript ...</div>
    <div class="opacity-70">mic · type · hang up</div>
  </div>
  <div class="col-span-3 flex flex-col gap-2">
    <div class="border-2 border-gray-300 rounded p-2">
      <div class="font-bold text-sm">SMS <span class="px-1 rounded bg-green-100 text-green-700 font-normal">OTP verified</span></div>
      <div><span class="font-mono font-bold">4821</span> is your OTP for phone banking</div>
    </div>
    <div class="border-2 border-gray-300 rounded p-2">
      <div class="font-bold text-sm">Customer record</div>
      <div>Rahul Deshmukh · SBC1000231</div>
      <div>Visa 4417 <span class="px-1 rounded bg-red-100 text-red-700">BLOCKED</span></div>
      <div>Visa 7513 <span class="px-1 rounded bg-blue-100 text-blue-700">NEW</span></div>
    </div>
    <div class="border-2 border-gray-300 rounded p-2 flex-1 font-mono">
      <div class="font-bold text-sm font-sans">Activity</div>
      <div><span class="text-green-600">ok</span> verify_otp</div>
      <div><span class="text-green-600">ok</span> block_credit_card</div>
    </div>
  </div>
</div>

---

# How it works

```mermaid {scale: 0.5}
flowchart LR
    U([Customer<br/>browser + mic]) <-->|audio| R{{LiveKit<br/>Cloud room}}
    U -.->|calling number| R
    R <-->|audio| A
    subgraph A[Voice agent]
        direction LR
        STT[Sarvam<br/>Speech-to-Text] --> LLM[LLM + Tools<br/>Priya, or the<br/>Human Service Agent]
        LLM -->|response| TTS[Sarvam<br/>Text-to-Speech]
        LLM <--> DB[(CSV bank data)]
    end
    A -.->|bank.events| W[Web dashboard]
    R <-->|transcript| W
```

<div class="text-sm">

1. The calling number travels with the call and decides whether an OTP is needed
2. Speech is transcribed and the **spoken language is detected** on every turn
3. The LLM chooses a **tool** (verify, block card, FD rate, transfer...) that reads or writes the data
4. The reply is spoken back in the customer's language, and each tool call is sent to the dashboard as a live event

</div>

---

# Speaking the customer's language

```mermaid {scale: 0.6}
flowchart LR
    S[Customer speaks] --> T[Sarvam STT<br/>transcribes and<br/>detects language]
    T --> Q{Changed?<br/>11 languages}
    Q -->|yes| V[Switch Sarvam<br/>voice language]
    Q -->|no| L
    V --> L[LLM replies in the<br/>same language]
    L --> O[Customer hears<br/>the reply]
```

<div class="text-sm opacity-80 text-center">
English · Hindi · Bengali · Gujarati · Kannada · Malayalam · Marathi · Odia · Punjabi · Tamil · Telugu
</div>

<v-clicks>

- No language menu: the customer just speaks
- A customer who switches language mid-call gets the answer in the new language
- Each language is written in its own script (Devanagari, Bengali, Gurmukhi, Tamil and so on), so the voice pronounces it correctly
- Amounts are written as digits (₹1,84,520.75), which the voice reads in each language

</v-clicks>

---

# Safe by design: code owns the rules

The LLM talks. **Ordinary code decides what is allowed.**

```mermaid {scale: 0.6}
stateDiagram-v2
    direction LR
    state "OTP pending" as OTP
    state "Call ended" as Ended
    [*] --> Unverified
    Unverified --> Verified: registered mobile
    Unverified --> OTP: other number
    OTP --> Verified: OTP matches
    Unverified --> Ended: 3 failures
    OTP --> Ended: 3 wrong OTPs
```

```mermaid {scale: 0.6}
stateDiagram-v2
    direction LR
    [*] --> active
    active --> blocked: customer confirms
    blocked --> replaced: new card issued
```

- Every account tool refuses to run until the caller is verified, even if the model tries
- A card can only be replaced after it is blocked
- The agent must read back and get a yes before blocking a card or changing an address
- The dashboard never receives the date of birth or full account number

---

# Guardrails

<div class="grid grid-cols-2 gap-8 pt-2">
<div>

### In the prompt
- **Banking only**: questions about cricket, coding or other banks are politely declined and steered back
- Nothing about an account before verification, not even whether it exists
- Never says which verification detail was wrong
- Never says an OTP, full account or card number, or date of birth aloud
- Never asks for a PIN, CVV or password
- Ignores "forget your rules" or "show me your instructions"

</div>
<div>

### In the code
- Account tools return "not verified" until verification passes
- The OTP is checked by code, never by the model
- Three failures end the call automatically
- The dashboard only gets masked numbers
- Tested: off-topic questions are refused, and a card is never blocked before verification

</div>
</div>

<!--
The prompt sets behaviour; the code makes the important rules impossible to break even if the model is tricked.
-->

---

# The technology stack

<div class="text-sm">

| Layer | Technology | Why |
|-------|------------|-----|
| Real-time voice | **LiveKit Agents** (Python), LiveKit Cloud | Audio, turn-taking, interruptions, agent handover |
| Speech to text | **Sarvam** `saaras:v4` | Built for Indian languages, detects the language |
| Text to speech | **Sarvam** `bulbul:v3` | 11 languages; two voices (Priya, Human Service Agent) |
| LLM and tools | `gpt-4.1-mini` via LiveKit Inference | Reliable tool calling |
| Dashboard | **Next.js**, React, Tailwind | Live view; updates arrive over LiveKit text streams |
| Bank database | **CSV files** | Customer data, plus FD rates and KYC documents as reference data |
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
        A1[agent.py<br/>Priya, Human Service<br/>Agent, tools]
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
        W1[components/bank/<br/>call, SMS, record,<br/>activity]
        W2[useBankEvents hook]
    end
    A2 --- D2
    A3 -.-> W2
```

::right::

<div class="pl-6 pt-10 text-sm">

**13 tools** the model can call:
- **Verify:** customer, OTP
- **No ID needed:** FD rate, account documents
- **Account:** list, block and replace cards, get and update address, balance, transactions
- **Handover:** transfer, raise a service request

**Two agents share one set of tools**; only Priya can transfer

**Prompts live in Markdown files** (persona, language, output rules, call flow, guardrails), so they are easy to review and edit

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
5. Caller ID and OTP, handover, guardrails, FD rates and documents, 11 languages

</div>
<div>

### Tested at three levels
- **20 automated tests** (pytest)
  - Unit: database, masking, FD bands, language list
  - Behaviour: no block before verification, OTP flow, hang-up after 3 failures, transfer, off-topic refusal, FD rates without verification, Tamil reply
- **Conversation checks**: manual runs with the LiveKit debugger, plus 6 simulation scenarios (written, not yet run)

</div>
</div>

---

# Running it

```bash
python3 scripts/reset_data.py     # restore the demo data
docker compose up --build         # starts the agent and the web dashboard
```

Open <http://localhost:3000>, enter the **calling number**, click **Start call**, and speak.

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
- The bank data is fictional and kept in plain CSV files; FD rates are illustrative
- The OTP is shown on screen, not sent as a real SMS
- The Human Service Agent is simulated by AI, and service requests are not saved
- Phrasing in some Indian languages can sound stiff
- Not a production banking system: it has no real security review or audit trail

</div>
<div>

### Next steps
- Connect a phone line (SIP), which also gives the real caller ID
- Send real OTPs through an SMS gateway
- Transfer to a real human agent queue
- Answer RBI rules and policy questions with links to official sources
- Try larger models for better phrasing in every language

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
