import frappe
from frappe.model.document import Document
from frappe.utils import date_diff, getdate, today, add_days


class LeaveRequest(Document):

    def validate(self):
        self._validate_dates()
        self._calculate_total_days()
        self._fetch_manager()
        self._check_sick_leave_attachment()
        self._check_leave_balance()

    def on_submit(self):
        self.status = "Pending Approval"
        self.save(ignore_permissions=True)

    def on_cancel(self):
        self.status = "Cancelled"

    # ------------------------------------------------------------------
    # Validasi & kalkulasi
    # ------------------------------------------------------------------

    def _validate_dates(self):
        if not self.from_date or not self.to_date:
            return
        if getdate(self.from_date) > getdate(self.to_date):
            frappe.throw("Tanggal akhir tidak boleh sebelum tanggal mulai.")

    def _calculate_total_days(self):
        if self.from_date and self.to_date:
            if self.is_half_day:
                self.total_days = 0.5
            else:
                self.total_days = date_diff(self.to_date, self.from_date) + 1

    def _fetch_manager(self):
        if self.employee and not self.manager:
            self.manager = frappe.get_value("Employee", self.employee, "reports_to")

    def _check_sick_leave_attachment(self):
        if (
            self.leave_type == "Cuti Sakit"
            and self.total_days
            and self.total_days > 2
            and not self.attachment
        ):
            frappe.msgprint(
                "Cuti sakit lebih dari 2 hari memerlukan surat keterangan dokter.",
                indicator="orange",
                alert=True,
            )

    def _check_leave_balance(self):
        """Periksa sisa kuota cuti tahunan dari ERPNext Leave Allocation (opsional)."""
        if self.leave_type != "Cuti Tahunan":
            return
        try:
            allocation = frappe.db.sql("""
                SELECT SUM(total_leaves_allocated) - SUM(total_leaves_taken)
                FROM `tabLeave Allocation`
                WHERE employee = %s
                  AND leave_type = 'Annual Leave'
                  AND from_date <= %s
                  AND to_date >= %s
                  AND docstatus = 1
            """, (self.employee, self.from_date, self.to_date))
            if allocation and allocation[0][0] is not None:
                self.remaining_balance = float(allocation[0][0])
                if self.total_days and self.remaining_balance < self.total_days:
                    frappe.msgprint(
                        f"Sisa kuota cuti tahunan ({self.remaining_balance} hari) "
                        f"kurang dari yang diajukan ({self.total_days} hari).",
                        indicator="orange",
                        alert=True,
                    )
        except Exception:
            pass  # Jika tabel Leave Allocation tidak ada, skip


# ------------------------------------------------------------------
# Whitelisted API
# ------------------------------------------------------------------

@frappe.whitelist()
def approve_leave(docname: str, notes: str = "") -> dict:
    """Atasan langsung atau HR menyetujui permohonan cuti."""
    doc = frappe.get_doc("Leave Request", docname)
    _assert_can_approve(doc)

    doc.status = "Approved"
    doc.approval_notes = notes
    doc.approved_by = frappe.session.user
    doc.approval_date = frappe.utils.now()
    doc.save(ignore_permissions=True)
    frappe.msgprint(f"Cuti {docname} DISETUJUI.", alert=True, indicator="green")
    return {"status": "Approved"}


@frappe.whitelist()
def reject_leave(docname: str, notes: str = "") -> dict:
    """Atasan langsung atau HR menolak permohonan cuti."""
    doc = frappe.get_doc("Leave Request", docname)
    _assert_can_approve(doc)

    if not notes:
        frappe.throw("Alasan penolakan wajib diisi.")

    doc.status = "Rejected"
    doc.approval_notes = notes
    doc.approved_by = frappe.session.user
    doc.approval_date = frappe.utils.now()
    doc.save(ignore_permissions=True)
    frappe.msgprint(f"Cuti {docname} DITOLAK.", alert=True, indicator="red")
    return {"status": "Rejected"}


@frappe.whitelist()
def get_leave_summary(employee: str) -> dict:
    """Summary sisa cuti untuk ditampilkan di portal karyawan."""
    types = [
        "Cuti Tahunan", "Cuti Sakit", "Cuti Melahirkan",
        "Cuti Menikah", "Cuti Haji / Ibadah",
    ]
    result = {}
    for lt in types:
        used = frappe.db.count(
            "Leave Request",
            filters={
                "employee": employee,
                "leave_type": lt,
                "status": "Approved",
                "from_date": [">=", f"{frappe.utils.nowdate()[:4]}-01-01"],
            },
        )
        result[lt] = {"used": used}
    return result


def _assert_can_approve(doc):
    user = frappe.session.user
    roles = frappe.get_roles(user)
    is_manager = doc.manager and frappe.get_value("Employee", doc.manager, "user_id") == user
    has_hr = "HR Manager" in roles or "System Manager" in roles

    if not (is_manager or has_hr):
        frappe.throw("Anda tidak memiliki izin untuk memproses permohonan ini.")
