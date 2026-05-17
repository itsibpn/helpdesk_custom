"""
custom_helpdesk/utils/notifications.py
Semua email notification untuk tiga modul Custom Helpdesk.
"""
import frappe
from frappe.utils import get_url_to_form


# ─────────────────────────────────────────────────────────────
# ASSET LOAN
# ─────────────────────────────────────────────────────────────

def on_asset_loan_submit(doc, method):
    """Kirim email ke atasan saat karyawan submit permintaan peminjaman."""
    _notify_manager(
        doc=doc,
        manager_field="manager",
        subject=f"[Helpdesk] Permintaan Peminjaman Aset – {doc.name}",
        message=f"""
        <p>Kepada Yth. Bapak/Ibu,</p>
        <p><b>{doc.full_name}</b> dari departemen <b>{doc.department}</b>
        mengajukan peminjaman aset:</p>
        <ul>
          <li>Jenis Aset : {doc.asset_type}</li>
          <li>Nama Aset  : {doc.asset_name or '-'}</li>
          <li>Tanggal    : {doc.loan_start_date} s/d {doc.loan_end_date}
                          ({doc.duration_days} hari)</li>
          <li>Tujuan     : {doc.purpose}</li>
        </ul>
        <p><a href="{get_url_to_form('Asset Loan Request', doc.name)}">
        Klik di sini untuk menyetujui / menolak</a></p>
        """,
    )


def on_asset_loan_update(doc, method):
    """Kirim email ke pemohon setelah status berubah."""
    if doc.status in ("Approved", "Rejected"):
        _notify_employee(
            doc=doc,
            subject=f"[Helpdesk] Peminjaman {doc.name} – {doc.status.upper()}",
            message=f"""
            <p>Kepada {doc.full_name},</p>
            <p>Permintaan peminjaman Anda <b>{doc.name}</b> ({doc.asset_type})
            telah <b>{doc.status}</b>.</p>
            {"<p>Catatan: " + doc.approval_notes + "</p>" if doc.approval_notes else ""}
            <p><a href="{get_url_to_form('Asset Loan Request', doc.name)}">
            Lihat detail</a></p>
            """,
        )


# ─────────────────────────────────────────────────────────────
# ROOM BOOKING
# ─────────────────────────────────────────────────────────────

def on_room_booking_submit(doc, method):
    """Notifikasi ke HR/Admin saat booking disubmit."""
    hr_users = _get_role_users("HR Manager")
    for user in hr_users:
        _send_email(
            recipients=[user],
            subject=f"[Helpdesk] Booking Ruang – {doc.name}",
            message=f"""
            <p><b>{doc.full_name}</b> mengajukan booking:</p>
            <ul>
              <li>Ruang       : {doc.room_name}</li>
              <li>Tipe        : {doc.booking_type}</li>
              <li>Tanggal     : {doc.booking_date}</li>
              <li>Waktu       : {doc.start_time} – {doc.end_time}</li>
              <li>Agenda      : {doc.agenda}</li>
            </ul>
            <p><a href="{get_url_to_form('Room Booking Request', doc.name)}">
            Proses di sini</a></p>
            """,
        )


def on_room_booking_update(doc, method):
    if doc.status in ("Approved", "Rejected"):
        zoom_info = (
            f"<p>Link Zoom: <a href='{doc.zoom_link}'>{doc.zoom_link}</a></p>"
            if doc.zoom_link else ""
        )
        _notify_employee(
            doc=doc,
            subject=f"[Helpdesk] Booking {doc.name} – {doc.status.upper()}",
            message=f"""
            <p>Kepada {doc.full_name},</p>
            <p>Booking ruang Anda <b>{doc.room_name}</b> pada
            <b>{doc.booking_date} {doc.start_time}–{doc.end_time}</b>
            telah <b>{doc.status}</b>.</p>
            {zoom_info}
            {"<p>Catatan: " + doc.approval_notes + "</p>" if doc.approval_notes else ""}
            """,
        )


# ─────────────────────────────────────────────────────────────
# LEAVE REQUEST
# ─────────────────────────────────────────────────────────────

def on_leave_request_submit(doc, method):
    _notify_manager(
        doc=doc,
        manager_field="manager",
        subject=f"[Helpdesk] Pengajuan Cuti – {doc.name}",
        message=f"""
        <p>Kepada Yth. Bapak/Ibu,</p>
        <p><b>{doc.full_name}</b> mengajukan permohonan cuti:</p>
        <ul>
          <li>Jenis Cuti : {doc.leave_type}</li>
          <li>Tanggal    : {doc.from_date} s/d {doc.to_date}
                          ({doc.total_days} hari)</li>
          <li>Alasan     : {doc.reason}</li>
          <li>Delegasi   : {doc.delegate_to or '-'}</li>
        </ul>
        <p><a href="{get_url_to_form('Leave Request', doc.name)}">
        Proses di sini</a></p>
        """,
    )


def on_leave_request_update(doc, method):
    if doc.status in ("Approved", "Rejected"):
        _notify_employee(
            doc=doc,
            subject=f"[Helpdesk] Cuti {doc.name} – {doc.status.upper()}",
            message=f"""
            <p>Kepada {doc.full_name},</p>
            <p>Pengajuan cuti Anda <b>{doc.leave_type}</b>
            ({doc.from_date} s/d {doc.to_date}) telah <b>{doc.status}</b>.</p>
            {"<p>Catatan atasan: " + doc.approval_notes + "</p>" if doc.approval_notes else ""}
            """,
        )


# ─────────────────────────────────────────────────────────────
# Helper functions
# ─────────────────────────────────────────────────────────────

def _notify_manager(doc, manager_field: str, subject: str, message: str):
    manager_emp = getattr(doc, manager_field, None)
    if not manager_emp:
        return
    manager_user = frappe.get_value("Employee", manager_emp, "user_id")
    if manager_user:
        _send_email([manager_user], subject, message)


def _notify_employee(doc, subject: str, message: str):
    emp_user = frappe.get_value("Employee", doc.employee, "user_id")
    if emp_user:
        _send_email([emp_user], subject, message)


def _send_email(recipients: list, subject: str, message: str):
    frappe.sendmail(
        recipients=recipients,
        subject=subject,
        message=message,
        now=True,
    )


def _get_role_users(role: str) -> list:
    return frappe.db.sql_list(
        """SELECT DISTINCT u.email
           FROM `tabHas Role` hr
           JOIN `tabUser` u ON u.name = hr.parent
           WHERE hr.role = %s AND u.enabled = 1""",
        role,
    )
