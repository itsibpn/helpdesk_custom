app_name = "custom_helpdesk"
app_title = "Custom Helpdesk"
app_publisher = "Your Company"
app_description = "Helpdesk kustom dengan fitur peminjaman aset/ruang, dan pengajuan cuti"
app_email = "admin@company.com"
app_license = "MIT"
app_version = "1.0.0"

# ---------------------------------------------------------
# DocType mapping
# ---------------------------------------------------------
fixtures = [
    {"dt": "Workflow", "filters": [["name", "in", [
        "Asset Loan Workflow",
        "Room Booking Workflow",
        "Leave Request Workflow",
    ]]]},
    {"dt": "Workflow Action Master"},
    {"dt": "Email Template", "filters": [["name", "like", "Helpdesk%"]]},
]

# ---------------------------------------------------------
# Notification / Email triggers (via Frappe Email Alerts)
# ---------------------------------------------------------
doc_events = {
    "Asset Loan Request": {
        "on_submit":  "custom_helpdesk.utils.notifications.on_asset_loan_submit",
        "on_update":  "custom_helpdesk.utils.notifications.on_asset_loan_update",
    },
    "Room Booking Request": {
        "on_submit":  "custom_helpdesk.utils.notifications.on_room_booking_submit",
        "on_update":  "custom_helpdesk.utils.notifications.on_room_booking_update",
    },
    "Leave Request": {
        "on_submit":  "custom_helpdesk.utils.notifications.on_leave_request_submit",
        "on_update":  "custom_helpdesk.utils.notifications.on_leave_request_update",
    },
}

# ---------------------------------------------------------
# Scheduled Tasks
# ---------------------------------------------------------
scheduler_events = {
    "daily": [
        "custom_helpdesk.utils.reminders.send_pending_approval_reminder",
        "custom_helpdesk.utils.reminders.notify_overdue_asset_returns",
    ],
}

# ---------------------------------------------------------
# Web portal pages
# ---------------------------------------------------------
website_route_rules = [
    {"from_route": "/helpdesk", "to_route": "helpdesk"},
]

# ---------------------------------------------------------
# Role-based permissions are defined per DocType JSON below
# ---------------------------------------------------------
