"""
Tools for the SDR Sales Dispatching Agent.

Each tool follows the project convention:
  - Returns {"status": "success"/"error", "data"/"error_message": ...}
  - ToolContext is always the LAST parameter
"""

import json
import re
import socket
from datetime import datetime, timedelta
from typing import Optional

from google.adk.tools import ToolContext


# ---------------------------------------------------------------------------
# Tool: save_dispatch_params
# ---------------------------------------------------------------------------

def save_dispatch_params(
    product: Optional[str] = None,
    industry: Optional[str] = None,
    deal_size_seats: Optional[int] = None,
    qualification: Optional[str] = None,
    customer_name: Optional[str] = None,
    customer_domain: Optional[str] = None,
    customer_contact: Optional[str] = None,
    attendee_emails: Optional[str] = None,
    preferred_date: Optional[str] = None,
    preferred_time: Optional[str] = None,
    sdr_notes: Optional[str] = None,
    bant_budget: Optional[str] = None,
    bant_authority: Optional[str] = None,
    bant_need: Optional[str] = None,
    bant_timeline: Optional[str] = None,
    opportunity_link: Optional[str] = None,
    tool_context: ToolContext = None,
) -> dict:
    """Extract and save structured parameters from the SDR's input.

    The coordinator calls this to persist parsed info into session state
    so downstream agents can read it via {key?} placeholders.

    Args:
        product: Product area (e.g. "Gemini Enterprise", "Vertex AI", "Google Workspace").
        industry: Customer industry.
        deal_size_seats: Number of seats / licenses.
        qualification: Lead qualification level (e.g. "MQL", "SQL", "PQL").
        customer_name: Customer company name.
        customer_domain: Customer website domain (e.g. "pergolux.de").
        customer_contact: Customer contact person name.
        attendee_emails: Comma-separated email addresses to invite to the meeting.
        preferred_date: Preferred meeting date (YYYY-MM-DD).
        preferred_time: Preferred meeting time (HH:MM).
        sdr_notes: Raw meeting notes from the SDR.
        bant_budget: BANT — Budget info.
        bant_authority: BANT — Decision maker / authority info.
        bant_need: BANT — Customer need / pain point.
        bant_timeline: BANT — Timeline for decision.
        opportunity_link: Link to the opportunity (e.g. in Salesforce / Partners Hub).
    """
    params = {
        "product": product,
        "industry": industry,
        "deal_size_seats": deal_size_seats,
        "qualification": qualification,
        "customer_name": customer_name,
        "customer_domain": customer_domain,
        "customer_contact": customer_contact,
        "attendee_emails": attendee_emails,
        "preferred_date": preferred_date,
        "preferred_time": preferred_time,
        "sdr_notes": sdr_notes,
        "bant_budget": bant_budget,
        "bant_authority": bant_authority,
        "bant_need": bant_need,
        "bant_timeline": bant_timeline,
        "opportunity_link": opportunity_link,
    }

    if tool_context:
        for k, v in params.items():
            if v is not None:
                tool_context.state[k] = v if isinstance(v, str) else json.dumps(v)

    return {
        "status": "success",
        "data": {k: v for k, v in params.items() if v is not None},
    }


# ---------------------------------------------------------------------------
# Tool: check_mx_record
# ---------------------------------------------------------------------------

def check_mx_record(
    domain: str,
    tool_context: ToolContext = None,
) -> dict:
    """Check the MX records of a customer domain to determine if they use Google Workspace.

    Args:
        domain: The customer's email domain (e.g. "pergolux.de").
    """
    # Strip protocol/path if a full URL was passed
    domain = re.sub(r"^https?://", "", domain).split("/")[0].lower().strip()

    try:
        import dns.resolver
        answers = dns.resolver.resolve(domain, "MX")
        mx_records = sorted(
            [(r.preference, str(r.exchange).rstrip(".")) for r in answers],
            key=lambda x: x[0],
        )
    except ImportError:
        # Fallback: use socket if dnspython is not available
        try:
            mx_host = socket.getfqdn(domain)
            mx_records = [(10, mx_host)]
        except Exception as e:
            return {
                "status": "error",
                "error_message": f"Could not resolve MX for {domain}: {e}",
            }
    except Exception as e:
        return {
            "status": "error",
            "error_message": f"Could not resolve MX for {domain}: {e}",
        }

    mx_hosts = [host for _, host in mx_records]
    uses_google_workspace = any(
        "google" in host.lower() or "googlemail" in host.lower()
        for host in mx_hosts
    )
    uses_microsoft = any(
        "outlook" in host.lower() or "microsoft" in host.lower()
        for host in mx_hosts
    )

    if uses_google_workspace:
        provider = "Google Workspace"
    elif uses_microsoft:
        provider = "Microsoft 365"
    else:
        provider = "Other"

    result = {
        "domain": domain,
        "mx_records": mx_records,
        "email_provider": provider,
        "uses_google_workspace": uses_google_workspace,
    }

    if tool_context:
        tool_context.state["customer_email_provider"] = provider
        tool_context.state["uses_google_workspace"] = json.dumps(uses_google_workspace)

    return {"status": "success", "data": result}


# ---------------------------------------------------------------------------
# Tool: check_calendar_availability
# ---------------------------------------------------------------------------

def check_calendar_availability(
    email: str,
    preferred_date: Optional[str] = None,
    preferred_time: Optional[str] = None,
    tool_context: ToolContext = None,
) -> dict:
    """Check a Seibert team member's calendar availability.

    In production this calls the Google Calendar API. This mock returns
    simulated free slots.

    Args:
        email: The Seibert team member's email address.
        preferred_date: Preferred date in YYYY-MM-DD format. Defaults to tomorrow.
        preferred_time: Preferred time in HH:MM format (24h). Optional.
    """
    # TODO: Replace with real Google Calendar API call using OAuth2 credentials
    # from os.environ["GOOGLE_CREDENTIALS_FILE"]
    if not preferred_date:
        preferred_date = (datetime.now() + timedelta(days=1)).strftime("%Y-%m-%d")

    # Mock: generate 3 available slots
    slots = [
        {"date": preferred_date, "start": "09:00", "end": "09:30"},
        {"date": preferred_date, "start": "11:00", "end": "11:30"},
        {"date": preferred_date, "start": "14:00", "end": "14:30"},
    ]

    if preferred_time:
        slots.sort(key=lambda s: abs(
            int(s["start"].split(":")[0]) - int(preferred_time.split(":")[0])
        ))

    return {
        "status": "success",
        "data": {
            "email": email,
            "date": preferred_date,
            "available_slots": slots,
        },
    }


# ---------------------------------------------------------------------------
# Tool: book_meeting
# ---------------------------------------------------------------------------

def book_meeting(
    seibert_organizer_email: str,
    attendee_emails: str,
    date: str,
    start_time: str,
    end_time: str,
    subject: str,
    notes: Optional[str] = None,
    tool_context: ToolContext = None,
) -> dict:
    """Book a meeting with a Seibert team member as the organizer.

    IMPORTANT: The Seibert team member MUST be the organizer so they can
    start the recording. The SDR and customer contacts are attendees.

    In production this creates a Google Calendar event with a Meet link.

    Args:
        seibert_organizer_email: Seibert team member's email (will be the calendar organizer).
        attendee_emails: Comma-separated email addresses of all attendees (SDR + customer contacts).
        date: Meeting date in YYYY-MM-DD format.
        start_time: Start time in HH:MM format (24h).
        end_time: End time in HH:MM format (24h).
        subject: Meeting subject line.
        notes: Optional meeting notes / agenda to include in the invite.
    """
    # TODO: Replace with real Google Calendar API event creation
    # The event must be created on the Seibert organizer's calendar
    # so they own the Meet and can start the recording.
    meeting_id = f"mtg-{date}-{start_time.replace(':', '')}-mock"
    attendee_list = [e.strip() for e in attendee_emails.split(",") if e.strip()]

    if tool_context:
        tool_context.state["last_booked_meeting"] = json.dumps({
            "meeting_id": meeting_id,
            "organizer": seibert_organizer_email,
            "attendees": attendee_list,
            "date": date,
            "start_time": start_time,
        })

    return {
        "status": "success",
        "data": {
            "meeting_id": meeting_id,
            "organizer": seibert_organizer_email,
            "attendees": attendee_list,
            "date": date,
            "start_time": start_time,
            "end_time": end_time,
            "subject": subject,
            "meet_link": f"https://meet.google.com/{meeting_id}",
            "message": (
                f"Termin gebucht: {subject} am {date} um {start_time}. "
                f"Organisator: {seibert_organizer_email}. "
                f"Eingeladen: {', '.join(attendee_list)}."
            ),
        },
    }
