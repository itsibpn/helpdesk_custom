import frappe
from frappe.model.document import Document
from frappe.utils import getdate, today


class RoomBookingRequest(Document):

    def validate(self):
        self._validate_dates()
        self._check_double_booking()

    def on_submit(self):
        self.status = "Pending Approval"
        self.save(ignore_permissions=True)

    def on_cancel(self):
        self.status = "Cancelled"

    # ------------------------------------------------------------------
    # Validasi
    # ------------------------------------------------------------------

    def _validate_dates(self):
        if self.booking_date and getdate(self.booking_date) < getdate(today()):
            frappe.throw("Tanggal booking tidak boleh di masa lalu.")
        if self.start_time and self.end_time and self.start_time >= self.end_time:
            frappe.throw("Waktu selesai harus lebih akhir dari waktu mulai.")

    def _check_double_booking(self):
        """Cek konflik jadwal pada ruang yang sama."""
        if not (self.room_name and self.booking_date and self.start_time and self.end_time):
            return

        conflict = frappe.db.sql("""
            SELECT name FROM `tabRoom Booking Request`
            WHERE room_name = %(room)s
              AND booking_date = %(date)s
              AND status IN ('Pending Approval', 'Approved')
              AND name != %(self)s
              AND (
                  (start_time < %(end)s AND end_time > %(start)s)
              )
        """, {
            "room": self.room_name,
            "date": self.booking_date,
            "start": self.start_time,
            "end": self.end_time,
            "self": self.name,
        })

        if conflict:
            frappe.throw(
                f"Ruang <b>{self.room_name}</b> sudah dibooking pada waktu tersebut. "
                f"Dokumen konflik: {conflict[0][0]}"
            )


# ------------------------------------------------------------------
# Whitelisted API
# ------------------------------------------------------------------

@frappe.whitelist()
def approve_booking(docname: str, notes: str = "", zoom_link: str = "") -> dict:
    doc = frappe.get_doc("Room Booking Request", docname)
    _require_admin_or_hr()

    doc.status = "Approved"
    doc.approval_notes = notes
    doc.approved_by = frappe.session.user
    if zoom_link:
        doc.zoom_link = zoom_link
    doc.save(ignore_permissions=True)
    frappe.msgprint(f"Booking {docname} DISETUJUI.", alert=True, indicator="green")
    return {"status": "Approved", "zoom_link": zoom_link}


@frappe.whitelist()
def reject_booking(docname: str, notes: str = "") -> dict:
    doc = frappe.get_doc("Room Booking Request", docname)
    _require_admin_or_hr()

    if not notes:
        frappe.throw("Catatan penolakan wajib diisi.")

    doc.status = "Rejected"
    doc.approval_notes = notes
    doc.approved_by = frappe.session.user
    doc.save(ignore_permissions=True)
    frappe.msgprint(f"Booking {docname} DITOLAK.", alert=True, indicator="red")
    return {"status": "Rejected"}


@frappe.whitelist()
def get_room_schedule(room_name: str, date: str) -> list:
    """Ambil jadwal ruang tertentu untuk kalender."""
    bookings = frappe.get_all(
        "Room Booking Request",
        filters={
            "room_name": room_name,
            "booking_date": date,
            "status": ["in", ["Pending Approval", "Approved"]],
        },
        fields=["name", "title", "start_time", "end_time", "full_name", "status"],
        order_by="start_time",
    )
    return bookings


def _require_admin_or_hr():
    roles = frappe.get_roles(frappe.session.user)
    if not any(r in roles for r in ("HR Manager", "System Manager", "Administrator")):
        frappe.throw("Hanya HR Manager atau Administrator yang dapat memproses booking ini.")
