"""
custom_helpdesk/utils/reminders.py
Scheduled tasks harian untuk pengingat otomatis.
"""
import frappe
from frappe.utils import today, add_days, get_url_to_form


def send_pending_approval_reminder():
    """
    Kirim reminder harian ke para approver untuk dokumen
    yang sudah > 2 hari masih Pending Approval.
    """
    doctypes = [
        ("Asset Loan Request", "manager"),
        ("Leave Request", "manager"),
        ("Room Booking Request", None),   # HR Manager
    ]

    for doctype, manager_field in doctypes:
        pending_docs = frappe.get_all(
            doctype,
            filters={"status": "Pending Approval"},
            fields=["name", "employee", "full_name", manager_field or "name", "modified"],
        )

        for doc in pending_docs:
            days_pending = (
                frappe.utils.date_diff(today(), str(doc.modified)[:10])
                if doc.modified else 0
            )
            if days_pending < 2:
                continue

            if manager_field:
                mgr_emp = doc.get(manager_field)
                approver_email = frappe.get_value("Employee", mgr_emp, "user_id") if mgr_emp else None
            else:
                approver_email = None

            if not approver_email:
                # Fallback ke HR Manager
                hr_users = frappe.db.sql_list(
                    "SELECT DISTINCT parent FROM `tabHas Role` WHERE role='HR Manager' AND parenttype='User'"
                )
                approver_email = hr_users[0] if hr_users else None

            if approver_email:
                frappe.sendmail(
                    recipients=[approver_email],
                    subject=f"[Reminder] Dokumen Menunggu Approval: {doc.name}",
                    message=f"""
                    <p>Pengingat: Dokumen <b>{doc.name}</b> ({doctype}) dari
                    <b>{doc.get('full_name', doc.employee)}</b>
                    sudah menunggu approval selama <b>{days_pending} hari</b>.</p>
                    <p><a href="{get_url_to_form(doctype, doc.name)}">Proses sekarang</a></p>
                    """,
                    now=False,
                )


def notify_overdue_asset_returns():
    """
    Kirim notifikasi ke karyawan + HR jika aset belum dikembalikan
    setelah melewati tanggal jatuh tempo.
    """
    overdue = frappe.get_all(
        "Asset Loan Request",
        filters={
            "status": "Approved",
            "loan_end_date": ["<", today()],
        },
        fields=["name", "employee", "full_name", "asset_type", "asset_name", "loan_end_date"],
    )

    for doc in overdue:
        emp_user = frappe.get_value("Employee", doc.employee, "user_id")
        days_overdue = frappe.utils.date_diff(today(), str(doc.loan_end_date))
        msg = f"""
        <p>Pengingat: Peminjaman aset <b>{doc.asset_name or doc.asset_type}</b>
        (Dokumen: {doc.name}) atas nama <b>{doc.full_name}</b>
        sudah melewati batas kembali <b>{days_overdue} hari</b>.</p>
        <p>Tanggal jatuh tempo: <b>{doc.loan_end_date}</b></p>
        <p><a href="{get_url_to_form('Asset Loan Request', doc.name)}">Lihat detail</a></p>
        """
        if emp_user:
            frappe.sendmail(
                recipients=[emp_user],
                subject=f"[Reminder] Kembalikan Aset – {doc.name} (Terlambat {days_overdue} hari)",
                message=msg,
                now=False,
            )
