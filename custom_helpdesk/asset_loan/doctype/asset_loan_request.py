import frappe
from frappe.model.document import Document
from frappe.utils import date_diff, today, getdate


class AssetLoanRequest(Document):

    def validate(self):
        self._set_duration()
        self._validate_dates()
        self._fetch_manager()

    def on_submit(self):
        self.status = "Pending Approval"
        self.save(ignore_permissions=True)

    def on_cancel(self):
        self.status = "Draft"

    # ------------------------------------------------------------------
    # Private helpers
    # ------------------------------------------------------------------

    def _set_duration(self):
        if self.loan_start_date and self.loan_end_date:
            self.duration_days = date_diff(self.loan_end_date, self.loan_start_date)
            if self.duration_days < 0:
                frappe.throw("Tanggal kembali tidak boleh sebelum tanggal mulai pinjam.")

    def _validate_dates(self):
        if self.loan_start_date and getdate(self.loan_start_date) < getdate(today()):
            frappe.throw("Tanggal mulai pinjam tidak boleh di masa lalu.")

    def _fetch_manager(self):
        if self.employee and not self.manager:
            emp = frappe.get_value("Employee", self.employee, "reports_to")
            self.manager = emp


# ------------------------------------------------------------------
# Whitelisted API — dipanggil dari JS (frappe.call)
# ------------------------------------------------------------------

@frappe.whitelist()
def approve_request(docname: str, notes: str = "") -> dict:
    """Atasan atau HR menyetujui permintaan peminjaman."""
    doc = frappe.get_doc("Asset Loan Request", docname)
    _check_approver_permission(doc)

    doc.status = "Approved"
    doc.approval_notes = notes
    doc.approved_by = frappe.session.user
    doc.approval_date = frappe.utils.now()
    doc.save(ignore_permissions=True)
    frappe.msgprint(f"Peminjaman {docname} telah DISETUJUI.", alert=True, indicator="green")
    return {"status": "Approved"}


@frappe.whitelist()
def reject_request(docname: str, notes: str = "") -> dict:
    """Atasan atau HR menolak permintaan peminjaman."""
    doc = frappe.get_doc("Asset Loan Request", docname)
    _check_approver_permission(doc)

    if not notes:
        frappe.throw("Catatan penolakan wajib diisi.")

    doc.status = "Rejected"
    doc.approval_notes = notes
    doc.approved_by = frappe.session.user
    doc.approval_date = frappe.utils.now()
    doc.save(ignore_permissions=True)
    frappe.msgprint(f"Peminjaman {docname} telah DITOLAK.", alert=True, indicator="red")
    return {"status": "Rejected"}


@frappe.whitelist()
def mark_returned(docname: str, return_date: str = None) -> dict:
    """HR / Admin mencatat pengembalian aset."""
    doc = frappe.get_doc("Asset Loan Request", docname)
    if doc.status != "Approved":
        frappe.throw("Hanya peminjaman berstatus Approved yang bisa dikembalikan.")
    doc.status = "Returned"
    doc.actual_return_date = return_date or today()
    doc.save(ignore_permissions=True)
    return {"status": "Returned"}


# ------------------------------------------------------------------
# Internal permission guard
# ------------------------------------------------------------------

def _check_approver_permission(doc):
    user = frappe.session.user
    user_roles = frappe.get_roles(user)
    is_manager = doc.manager and frappe.get_value("Employee", doc.manager, "user_id") == user
    has_hr_role = "HR Manager" in user_roles or "System Manager" in user_roles

    if not (is_manager or has_hr_role):
        frappe.throw("Anda tidak memiliki izin untuk melakukan approval pada dokumen ini.")
