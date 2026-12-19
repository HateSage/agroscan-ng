# AgroScan-NG

AgroScan-NG is an agricultural assistant for Nigerian farmers. A farmer
describes crop symptoms in plain (or Pidgin-ish) English, and the engine
matches the description against a knowledge base of common Nigerian crop
problems, returning ranked candidate diagnoses with confidence, treatment
steps, and prevention advice. It also compares produce prices across major
markets net of transport cost, and turns a simple weather forecast into
concrete farming actions.

## What it does

- **Symptom diagnosis:** knowledge base covering cassava mosaic disease,
  cassava bacterial blight, maize streak virus, fall armyworm, tomato late
  blight, yam anthracnose, rice blast, and cocoa black pod. `diagnose(crop,
  symptom_text)` scores keyword matches and returns ranked candidates with
  confidence, matched symptoms, severity, treatment, and prevention.
- **Local-language advice snippets:** short Pidgin, Yoruba, Hausa, and Igbo
  one-liners per severity level. These are **template phrases** — fixed
  urgency lines, not full translations of the treatment steps.
- **Market price comparison:** price table (₦ per 50kg bag) for garri,
  maize, yam, rice, tomato, and cassava across markets including Mile 12
  (Lagos), Bodija (Ibadan), Onitsha Main, Dawanau (Kano), Ariaria (Aba), and
  Zaki Biam (Benue). `best_markets()` ranks markets by net return per bag
  after transport cost — the highest sticker price is not always the best
  money.
- **Weather advice rules:** from forecast rain (mm) and temperature (°C) to
  actions such as clearing drainage, postponing fertilizer, mulching, or
  scouting for fungal disease in wet spells.

## Run it

```bash
python3 app.py
python3 -m unittest discover tests -v
```

Python 3 standard library only. No installs, no API keys, fully offline.
The demo follows a farmer describing cassava symptoms, prints the diagnosis
and treatment, weather advice, and the best market for 20 bags of garri.

## Scope and limitations

- Diagnosis is **symptom knowledge-base matching from described symptoms,
  NOT camera ML / image recognition**. It cannot see the plant; vague or
  overlapping descriptions can rank the wrong condition first.
- It is **not a substitute for agricultural extension officers** or a
  laboratory diagnosis. Confirm serious or spreading problems with your
  local ADP/extension office before spending on chemicals, and always
  follow pesticide label instructions.
- Market prices in the table are illustrative and move weekly; verify
  current prices before travelling. Transport costs are supplied by the
  caller.
- Weather advice uses simple rules from two forecast numbers; it is not a
  weather forecast itself.
