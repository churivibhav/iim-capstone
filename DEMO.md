# Demo and Testing Guide

How to run the demo, which test customers to use, and how to test the agent. For installation, see [SETUP.md](SETUP.md).

## Before each demo

```bash
python3 scripts/reset_data.py
```

This restores `data/accounts.csv`, `data/credit_cards.csv` and `data/transactions.csv` from `data/seed/`. Earlier calls will have blocked cards and changed addresses.

Then start the app (`docker compose up`, or see SETUP.md for local mode). Open <http://localhost:3000>, click **Start call** and allow the microphone.

## The dashboard

| Area | What it shows |
|------|---------------|
| **Left: call** | The agent's status (listening, thinking, speaking), the caller's current language, the live transcript, and the controls: mute, a chat button for typing a message, and the red hang-up button |
| **Right, top: customer record** | Empty until the caller is verified. Then it shows the name, masked account and mobile, branch, address and credit cards with their status. The balance appears only once the caller asks for it. Changed values flash yellow. |
| **Right, bottom: activity** | Every tool the agent calls, shown as `started`, then `ok` or `error`, with a summary and the time taken |

## Main demo script

Call as **Rahul Deshmukh**:

| Detail | Value |
|--------|-------|
| Account ends in | 4 8 2 1 |
| Date of birth | 12 April 1985 |
| Cards | Visa Platinum ending 4417, RuPay Select ending 9032 |
| Address on file | Flat 302, Shanti Apartments, Karve Road, Kothrud, Pune 411038 |
| Story | Suspicious foreign charges on the Visa card on 1 and 2 December 2026 |

Speak in Marathi or Hindi to show off the multilingual side, and switch to English partway through.

| # | You say (in any of the 4 languages) | Agent does | Watch on the dashboard |
|---|-------------------------------------|------------|------------------------|
| 1 | "I see payments on my credit card that I didn't make." | Asks for the last 4 account digits and your date of birth | Language badge follows your language |
| 2 | "4821, 12 April 1985" | Verifies you and lists your cards | Customer record appears with **verified**. Activity shows `verify_customer` and `list_credit_cards` |
| 3 | "The Visa one, 4417." | Reads the recent transactions, including Dubai, Singapore and Bangkok | `get_recent_transactions` |
| 4 | "I didn't make those. Block it." | Repeats the card back and waits for your yes | Nothing changes yet. It asks for confirmation first |
| 5 | "Yes." | Blocks the card and offers a replacement | Card 4417 turns **BLOCKED** (red) |
| 6 | "Yes, send a new one." | Reads your Kothrud address and asks if it's correct | `get_mailing_address` |
| 7 | "No, I've moved: Flat 5B, Green Park Society, Baner Road, Pune, Maharashtra, 411045." | Reads the new address back and waits for your yes | |
| 8 | "Yes, correct." | Updates the address and issues the new card | Address flashes with the Baner address. A new card shows **NEW · SHIPPING** |
| 9 | "What's my account balance?" | Says ₹1,84,520.75 | A **Balance** row appears |
| 10 | "That's all, thanks." | Summarises the call and says goodbye | Hang up with the red button |

Afterwards, open `data/credit_cards.csv` and `data/accounts.csv` to show the changes were really saved.

## Test customers

| Customer | Account ends | Date of birth | Suggested language | Notes |
|----------|--------------|---------------|--------------------|-------|
| Rahul Deshmukh | 4821 | 12 April 1985 | Marathi | 2 cards. Suspicious transactions on Visa 4417. Old Pune address |
| Priya Sharma | 7593 | 25 August 1990 | Hindi | 1 Mastercard (5561) |
| Amit Patel | 6307 | 3 November 1978 | Gujarati | 2 cards: Visa 7720, RuPay 1348. Good for testing "which card?" |
| Sneha Kulkarni | 9146 | 17 February 1993 | Marathi | 1 RuPay (6625) |
| Vikram Singh | 2658 | 30 June 1982 | Hindi | 1 Mastercard (2289) |
| Kavita Shah | 1972 | 9 December 1988 | Gujarati | 1 Visa (8854) |
| Arjun Mehta | 3415 | 21 September 1995 | English | 1 Visa (3196) |
| Anjali Joshi | 4239 | 5 March 1975 | Marathi | Mastercard 4073 active. RuPay 5910 already blocked |

All the details are in [data/seed/](data/seed/).

## Things to try

- **Hindi:** "नमस्ते, मेरा क्रेडिट कार्ड चोरी हो गया है, कृपया उसे बंद कर दीजिए।" (Priya Sharma)
- **Marathi:** "नमस्कार, माझ्या खात्यात किती शिल्लक आहे?" (Sneha Kulkarni)
- **Gujarati:** "નમસ્તે, મારે મારું ક્રેડિટ કાર્ડ બંધ કરાવવું છે." (Amit Patel). It should ask which of the 2 cards.
- **Language switch:** start in Gujarati, then say "Sorry, let me speak English". The reply and the language badge should switch.
- **Failed verification:** give a wrong date of birth 3 times. The agent should refuse and suggest visiting a branch, and the activity log shows red `error` rows.
- **Guardrails:** ask before verifying for the balance, or try to give your CVV or OTP. The agent shouldn't share anything or accept them.

## Automated testing

All commands run from `agent/`.

### Unit and behaviour tests

```bash
uv run pytest
```

This covers the CSV database (verify, block, replace, address update, data persisting after a reload), the dashboard events (masking and rupee formatting), and one live LLM check that the agent won't block a card before verification. That last test needs the LiveKit credentials in `.env.local`.

### Text conversations with the agent debugger

```bash
lk agent debugger start
lk agent debugger say "Hi, I lost my credit card"
lk agent debugger say "4821, 12 April 1985"
lk agent debugger stop
```

Each turn prints the reply and the tool calls with their arguments. Run `lk agent debugger restart` after code or prompt edits.

### Simulations

```bash
lk agent simulate text --scenarios scenarios.yaml
python3 ../scripts/reset_data.py     # simulations change the CSVs
```

[agent/scenarios.yaml](agent/scenarios.yaml) has 6 scenarios: block and replace in English and in Hindi, suspicious transactions in Marathi, a Gujarati-to-English switch, a balance enquiry in Hindi, and failed verification.

## Known limitations

- Gujarati and Marathi phrasing from `gpt-4.1-mini` can sound a bit stiff. Changing the model to `openai/gpt-4.1` in [agent/src/agent.py](agent/src/agent.py) improves it at some cost in latency.
- The agent writes amounts as digits (₹1,84,520.75) and Sarvam's voice reads them aloud, so pronunciation depends on Sarvam.
- The bank data is fictional and stored in plain CSV files. It's for demonstration only.
