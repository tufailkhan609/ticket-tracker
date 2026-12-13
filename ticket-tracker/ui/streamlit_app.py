"""Streamlit UI for the Mini Ticket Tracker starter repo."""

import os
from datetime import datetime

from dotenv import load_dotenv
import httpx  # HTTP client library used to call FastAPI endpoints
import streamlit as st

# Load `.env` variables (like API_URL) before calling `os.getenv(...)`.
load_dotenv()

API_URL = os.getenv("API_URL", "http://127.0.0.1:8000")

st.set_page_config(page_title="Mini Ticket Tracker", layout="centered")
st.title("Mini Ticket Tracker")

# 1. Form to create a new ticket via POST /tickets
with st.form("create_ticket"):
    st.subheader("New Ticket")
    title = st.text_input("Title", placeholder="Add PATCH endpoint for ticket status")
    description = st.text_area("Description", placeholder="Optional context")
    priority = st.selectbox("Priority", options=["low", "medium", "high"], index=1)
    submitted = st.form_submit_button("Create Ticket")

    if submitted:
        try:
            resp = httpx.post(
                f"{API_URL}/tickets",
                json={"title": title, "description": description, "priority": priority},
                timeout=5.0,  # 5 seconds timeout
            )
            if resp.status_code == 201:
                st.success("Ticket created.")
            else:
                st.error(f"Error ({resp.status_code}): {resp.text}")
        except httpx.HTTPError as exc:
            st.error(f"API request failed: {exc}")

STATUS_OPTIONS = ["open", "in_progress", "done"]
PRIORITY_OPTIONS = ["low", "medium", "high"]


def format_created_at(value: str) -> str:
    """Turn an ISO timestamp from the API into a readable string like '12 Dec 2026, 04:51 PM'."""
    try:
        return datetime.fromisoformat(value).astimezone().strftime("%d %b %Y, %I:%M %p")
    except ValueError:
        return value


# 2. Filters (sent to GET /tickets as query parameters)
st.subheader("All Tickets")
filter_col1, filter_col2 = st.columns(2)
status_filter = filter_col1.selectbox("Filter by status", ["all", *STATUS_OPTIONS])
priority_filter = filter_col2.selectbox("Filter by priority", ["all", *PRIORITY_OPTIONS])

params: dict[str, str] = {}
if status_filter != "all":
    params["status"] = status_filter
if priority_filter != "all":
    params["priority"] = priority_filter

# 3. Fetch and display tickets via GET /tickets
try:
    list_resp = httpx.get(f"{API_URL}/tickets", params=params, timeout=5.0)
    list_resp.raise_for_status()
    tickets = list_resp.json()
except httpx.HTTPError as exc:
    st.warning(f"Could not load tickets from {API_URL}: {exc}")
    tickets = []

if not tickets:
    st.info("No tickets found.")
else:
    for ticket in tickets:
        with st.container(border=True):
            st.markdown(
                f"**#{ticket['id']} {ticket['title']}** | priority: `{ticket['priority']}` "
                f"| status: `{ticket['status']}`"
            )
            if ticket["description"]:
                st.caption(ticket["description"])
            st.caption(f"Created: {format_created_at(ticket['created_at'])}")

            # 4. Update status via PATCH /tickets/{id}
            col_status, col_update, col_delete = st.columns([3, 1, 1])
            new_status = col_status.selectbox(
                "Status",
                STATUS_OPTIONS,
                index=STATUS_OPTIONS.index(ticket["status"]),
                key=f"status_{ticket['id']}",
                label_visibility="collapsed",
            )
            if col_update.button("Update", key=f"update_{ticket['id']}"):
                try:
                    patch_resp = httpx.patch(
                        f"{API_URL}/tickets/{ticket['id']}",
                        json={"status": new_status},
                        timeout=5.0,
                    )
                    if patch_resp.status_code == 200:
                        st.rerun()  # reload so the new status shows immediately
                    else:
                        st.error(f"Error ({patch_resp.status_code}): {patch_resp.text}")
                except httpx.HTTPError as exc:
                    st.error(f"API request failed: {exc}")

            # 5. Delete via DELETE /tickets/{id}
            if col_delete.button("Delete", key=f"delete_{ticket['id']}"):
                try:
                    del_resp = httpx.delete(f"{API_URL}/tickets/{ticket['id']}", timeout=5.0)
                    if del_resp.status_code == 204:
                        st.rerun()
                    else:
                        st.error(f"Error ({del_resp.status_code}): {del_resp.text}")
                except httpx.HTTPError as exc:
                    st.error(f"API request failed: {exc}")
