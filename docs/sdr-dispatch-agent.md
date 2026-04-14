# SDR Sales Dispatching Agent

An ADK agent that helps Google SDRs (Sales Development Representatives) dispatch customer inquiries to the right Seibert team members and book meetings — all in real time during the SDR's initial customer call.

## Background

Google SDRs conduct outreach calls with potential customers. When a customer is interested in Gemini Enterprise (or related products), the SDR needs to connect them with the right Seibert expert — ideally booking a follow-up meeting on the spot, while still on the call. Today this involves back-and-forth communication to find the right person, check availability, and coordinate calendars.

This agent automates that entire flow. The SDR pastes their meeting notes (or uses hashtags) into the Google Chat interface, and the agent handles research, matching, and booking within seconds.

## What the agent does

1. **Parses the SDR's input** — extracts product, industry, deal size, qualification level, customer name, domain, and preferred meeting times from free text or hashtag shorthand (e.g. `#GeminiEnterprise #45Seats #MQL`).

2. **Asks for missing context** — prompts the SDR for BANT details (Budget, Authority, Need, Timeline), the opportunity link, and the customer's domain if not already provided. Keeps it brief since the SDR is mid-call.

3. **Checks the MX record** — performs a DNS MX lookup on the customer's domain to determine whether they already use Google Workspace, Microsoft 365, or another provider. This is immediately shared with the SDR as a conversation data point.

4. **Researches the customer** (autonomous, no SDR interaction needed):
   - Looks up the customer domain via web search for a company profile (size, industry, locations).
   - Searches Confluence to check if the customer is an existing Seibert customer, and surfaces any prior project history.
   - Searches the Google Partners Hub for an existing opportunity link.

5. **Finds matching Seibert team members** (autonomous):
   - Searches Confluence for team profile pages that match the required product expertise, industry experience, and deal size.
   - Presents the top 3 matches with a clear #1 recommendation and reasoning.

6. **Books the meeting** (interactive with SDR):
   - Asks the SDR for attendee email addresses (their own + the customer's).
   - Checks the recommended Seibert rep's calendar and presents available time slots.
   - The SDR picks a slot and the agent books the meeting.
   - **The Seibert team member is always the calendar organizer** so they can start the recording.

## Architecture

```
root_agent (Coordinator LlmAgent)
├── save_dispatch_params              — tool: extract structured params to session state
├── check_mx_record                   — tool: DNS MX lookup for Workspace detection
├── check_calendar_availability       — tool: check Seibert rep's calendar
├── book_meeting                      — tool: create calendar event (Seibert = organizer)
└── research_pipeline (SequentialAgent, autonomous)
    ├── customer_researcher           — google_search: domain research + existing customer + Partners Hub
    └── team_matcher                  — google_search: find matching Seibert reps via Confluence
```

### Why this structure?

The agent splits into **interactive** and **autonomous** parts:

- **Interactive (coordinator):** Calendar checks and booking stay with the coordinator because the SDR must confirm time slots and provide attendee emails in real time. The coordinator also handles all follow-up questions (BANT, opportunity link, etc.).

- **Autonomous (research_pipeline):** Customer research and team matching run sequentially without SDR interaction. The `SequentialAgent` ensures the customer is researched first (which may inform team matching), then the team matcher finds the right Seibert contacts.

### Data flow via session state

The coordinator writes extracted parameters to session state using `save_dispatch_params`. Downstream agents read them via ADK's `{key?}` placeholder syntax in their instructions. Key state values:

| Key | Written by | Read by |
|-----|-----------|---------|
| `product`, `industry`, `deal_size_seats`, `qualification` | coordinator | team_matcher |
| `customer_name`, `customer_domain` | coordinator | customer_researcher, team_matcher |
| `customer_email_provider`, `uses_google_workspace` | check_mx_record | customer_researcher |
| `preferred_date`, `preferred_time` | coordinator | coordinator (calendar check) |
| `customer_research_result` | customer_researcher (output_key) | coordinator (presents to SDR) |
| `team_match_result` | team_matcher (output_key) | coordinator (presents to SDR) |
| `bant_*`, `opportunity_link` | coordinator | included in meeting notes |

## Files

| File | Purpose |
|------|---------|
| `sdr_agent/__init__.py` | Package init, exports `root_agent` |
| `sdr_agent/agent.py` | Agent definitions — coordinator, research pipeline, sub-agents |
| `sdr_agent/tools.py` | Tool functions — `save_dispatch_params`, `check_mx_record`, `check_calendar_availability`, `book_meeting` |
| `sdr_main.py` | Entry point — local testing (`run`), deployment (`deploy`), cleanup (`delete`) |

## Tools

### save_dispatch_params
Extracts structured fields from the SDR's input and writes them to session state. Handles product, industry, deal size, qualification, BANT fields, customer info, preferred dates, and opportunity links.

### check_mx_record
Performs a DNS MX record lookup on the customer's domain. Detects Google Workspace (MX hosts containing "google" or "googlemail"), Microsoft 365 (hosts containing "outlook" or "microsoft"), or other providers. Uses the `dnspython` library with a `socket` fallback.

### check_calendar_availability
Checks a Seibert team member's calendar for available time slots. Currently returns mock data. **TODO:** Replace with Google Calendar API integration using OAuth2 credentials from `GOOGLE_CREDENTIALS_FILE`.

### book_meeting
Creates a calendar event. The `seibert_organizer_email` parameter is the event organizer (required so Seibert can start the meeting recording). Attendees are provided as a comma-separated string. Currently returns mock data. **TODO:** Replace with Google Calendar API event creation.

## Confluence setup (prerequisite)

The agent uses Gemini Enterprise's `google_search` tool, which at runtime queries configured data source connectors. For this agent to work, the Gemini Enterprise instance needs:

1. **A Confluence connector** indexing a space with **team profile pages** — each page should include:
   - Name, email, role
   - Product expertise (e.g. Gemini Enterprise, Vertex AI, Google Workspace)
   - Industry experience (e.g. Manufacturing, Retail, Healthcare, Construction)
   - Deal size experience (SMB, Mid-Market, Large Enterprise)
   - Languages spoken

2. **A Confluence connector** (same or separate space) indexing **customer/CRM data** — so the agent can check if a customer is already known to Seibert.

3. Optionally, a **Partners Hub connector** so the agent can look up existing opportunities.

## Example conversation

```
SDR:  #GeminiEnterprise #45Seats #MQL Pergolux (pergolux.de) — 80 Vertriebler
      entlasten, Wunschtermin morgen 10:00

Agent: Ich habe folgendes erfasst:
       - Produkt: Gemini Enterprise
       - Seats: 45
       - Qualifikation: MQL
       - Kunde: Pergolux (pergolux.de)
       - Wunschtermin: morgen 10:00

       Kannst du kurz den BANT-Kontext und einen Link zur Opportunity teilen?

       MX-Check: pergolux.de nutzt Google Workspace ✓

SDR:  Budget steht, Entscheider ist der VP Sales, brauchen eine Lösung bis Q3.
      Opportunity: [link]

Agent: Danke! Hier die Ergebnisse:

       Kunde: Pergolux — E-Commerce für Outdoor-Produkte, ~200 MA, 3 Standorte DE.
       Bestandskunde: Nein.
       Google Workspace: Ja ✓

       Empfohlene Seibert-Kollegen:
       1. Lisa Hoffmann (AE) — Construction/Retail-Erfahrung, 20-200 Seats ★
       2. Markus Braun (AE) — E-Commerce-Expertise, SMB
       3. Thomas Klein (SE) — für technische Deep-Dives

       Welche E-Mail-Adressen soll ich einladen? (Deine + Kundenkontakt)

SDR:  john.sdr@google.com, max.mueller@pergolux.de

Agent: Lisa Hoffmann hat morgen folgende Slots frei:
       - 09:00–09:30
       - 11:00–11:30
       - 14:00–14:30

       Welcher passt am besten?

SDR:  11 Uhr

Agent: Termin gebucht!
       - Gemini Enterprise — Pergolux Erstgespräch
       - Morgen, 11:00–11:30
       - Organisator: lisa.hoffmann@seibert.group
       - Teilnehmer: john.sdr@google.com, max.mueller@pergolux.de
       - Meet-Link: https://meet.google.com/...
```

## Local testing

```bash
# Set up environment
uv venv .venv && uv pip install -r requirements.txt

# Run locally
GOOGLE_CLOUD_PROJECT=gemini-enterprise-demo-02 \
GOOGLE_CLOUD_LOCATION=europe-west1 \
.venv/bin/python sdr_main.py run

# Run with custom input
.venv/bin/python sdr_main.py run --question "#VertexAI #200Seats #SQL Acme Corp (acme.com)"
```

Note: When running locally, `google_search` will use web search only (no Confluence connector). The full Confluence integration is available after deployment to Gemini Enterprise.

## Deployment

```bash
GOOGLE_CLOUD_PROJECT=gemini-enterprise-demo-02 \
GOOGLE_CLOUD_LOCATION=europe-west1 \
STAGING_BUCKET=gs://gemini-enterprise-demo-02-agent-staging \
.venv/bin/python sdr_main.py deploy
```

After deployment, register the agent in Gemini Enterprise. See [adk-gemini-enterprise-integration.md](adk-gemini-enterprise-integration.md) for instructions.

## Production TODOs

- [ ] Replace `check_calendar_availability` mock with Google Calendar API (FreeBusy query)
- [ ] Replace `book_meeting` mock with Google Calendar API event creation
- [ ] Set up OAuth2 credentials for Calendar access (`GOOGLE_CREDENTIALS_FILE`)
- [ ] Create and populate Confluence team profile pages
- [ ] Configure Gemini Enterprise Confluence connector
- [ ] Configure Gemini Enterprise Partners Hub connector (optional)
- [ ] Test end-to-end in Google Chat
