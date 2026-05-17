/**
 * custom_helpdesk/public/js/helpdesk_custom_buttons.js
 *
 * Menambahkan tombol Approve / Reject di form view ketiga DocType
 * untuk memudahkan atasan tanpa harus membuka Workflow Actions.
 */

// ─── ASSET LOAN REQUEST ───────────────────────────────────────────────
frappe.ui.form.on("Asset Loan Request", {
    refresh(frm) {
        set_status_indicator(frm);

        if (frm.doc.status === "Pending Approval" && !frm.doc.__islocal) {
            if (can_approve(frm, "Asset Loan Request")) {
                frm.add_custom_button(__("✓ Setujui"), () => {
                    prompt_approval(frm, "approve", (notes) => {
                        frappe.call({
                            method: "custom_helpdesk.asset_loan.doctype.asset_loan_request.approve_request",
                            args: { docname: frm.doc.name, notes },
                            callback: () => frm.reload_doc(),
                        });
                    });
                }, __("Tindakan")).addClass("btn-success");

                frm.add_custom_button(__("✗ Tolak"), () => {
                    prompt_rejection(frm, (notes) => {
                        frappe.call({
                            method: "custom_helpdesk.asset_loan.doctype.asset_loan_request.reject_request",
                            args: { docname: frm.doc.name, notes },
                            callback: () => frm.reload_doc(),
                        });
                    });
                }, __("Tindakan")).addClass("btn-danger");
            }
        }

        if (frm.doc.status === "Approved" && frappe.user.has_role("HR Manager")) {
            frm.add_custom_button(__("Tandai Dikembalikan"), () => {
                frappe.prompt(
                    { label: "Tanggal Pengembalian", fieldtype: "Date", reqd: 1, default: frappe.datetime.get_today() },
                    ({ value }) => {
                        frappe.call({
                            method: "custom_helpdesk.asset_loan.doctype.asset_loan_request.mark_returned",
                            args: { docname: frm.doc.name, return_date: value },
                            callback: () => frm.reload_doc(),
                        });
                    },
                    "Konfirmasi Pengembalian"
                );
            }, __("Tindakan"));
        }

        // Auto-fill employee dari user login
        if (frm.doc.__islocal && !frm.doc.employee) {
            frappe.call({
                method: "frappe.client.get_value",
                args: { doctype: "Employee", filters: { user_id: frappe.session.user }, fieldname: "name" },
                callback: (r) => {
                    if (r.message) frm.set_value("employee", r.message.name);
                },
            });
        }
    },

    loan_start_date(frm) { recalc_duration(frm); },
    loan_end_date(frm)   { recalc_duration(frm); },
});

function recalc_duration(frm) {
    if (frm.doc.loan_start_date && frm.doc.loan_end_date) {
        const diff = frappe.datetime.get_diff(frm.doc.loan_end_date, frm.doc.loan_start_date);
        frm.set_value("duration_days", diff < 0 ? 0 : diff);
    }
}


// ─── ROOM BOOKING REQUEST ─────────────────────────────────────────────
frappe.ui.form.on("Room Booking Request", {
    refresh(frm) {
        set_status_indicator(frm);

        if (frm.doc.status === "Pending Approval" && frappe.user.has_role("HR Manager")) {
            frm.add_custom_button(__("✓ Setujui"), () => {
                frappe.prompt(
                    [
                        { label: "Catatan (opsional)", fieldtype: "Small Text", fieldname: "notes" },
                        { label: "Link Zoom (jika ada)", fieldtype: "Data", fieldname: "zoom_link" },
                    ],
                    ({ notes, zoom_link }) => {
                        frappe.call({
                            method: "custom_helpdesk.room_booking.doctype.room_booking_request.approve_booking",
                            args: { docname: frm.doc.name, notes: notes || "", zoom_link: zoom_link || "" },
                            callback: () => frm.reload_doc(),
                        });
                    },
                    "Setujui Booking"
                );
            }, __("Tindakan")).addClass("btn-success");

            frm.add_custom_button(__("✗ Tolak"), () => {
                prompt_rejection(frm, (notes) => {
                    frappe.call({
                        method: "custom_helpdesk.room_booking.doctype.room_booking_request.reject_booking",
                        args: { docname: frm.doc.name, notes },
                        callback: () => frm.reload_doc(),
                    });
                });
            }, __("Tindakan")).addClass("btn-danger");
        }

        if (frm.doc.__islocal) autofill_employee(frm);
    },

    booking_type(frm) {
        // Filter opsi room_name berdasarkan tipe booking
        const zoom_types = ["Zoom / Video Conference"];
        const physical_types = ["Ruang Meeting Fisik", "Ruang Training", "Ruang Presentasi", "Aula / Event Space"];

        if (zoom_types.includes(frm.doc.booking_type)) {
            frm.set_df_property("room_name", "description", "Pilih akun Zoom yang tersedia");
        } else if (physical_types.includes(frm.doc.booking_type)) {
            frm.set_df_property("room_name", "description", "Pilih ruang fisik yang tersedia");
        }
    },
});


// ─── LEAVE REQUEST ───────────────────────────────────────────────────
frappe.ui.form.on("Leave Request", {
    refresh(frm) {
        set_status_indicator(frm);

        if (frm.doc.status === "Pending Approval" && !frm.doc.__islocal) {
            if (can_approve(frm, "Leave Request")) {
                frm.add_custom_button(__("✓ Setujui Cuti"), () => {
                    prompt_approval(frm, "approve", (notes) => {
                        frappe.call({
                            method: "custom_helpdesk.leave_request.doctype.leave_request.approve_leave",
                            args: { docname: frm.doc.name, notes },
                            callback: () => frm.reload_doc(),
                        });
                    });
                }, __("Tindakan")).addClass("btn-success");

                frm.add_custom_button(__("✗ Tolak Cuti"), () => {
                    prompt_rejection(frm, (notes) => {
                        frappe.call({
                            method: "custom_helpdesk.leave_request.doctype.leave_request.reject_leave",
                            args: { docname: frm.doc.name, notes },
                            callback: () => frm.reload_doc(),
                        });
                    });
                }, __("Tindakan")).addClass("btn-danger");
            }
        }

        if (frm.doc.__islocal) autofill_employee(frm);
    },

    from_date(frm) { recalc_leave_days(frm); },
    to_date(frm)   { recalc_leave_days(frm); },
    is_half_day(frm) { recalc_leave_days(frm); },
});

function recalc_leave_days(frm) {
    if (frm.doc.is_half_day) {
        frm.set_value("total_days", 0.5);
        return;
    }
    if (frm.doc.from_date && frm.doc.to_date) {
        const diff = frappe.datetime.get_diff(frm.doc.to_date, frm.doc.from_date) + 1;
        frm.set_value("total_days", diff < 0 ? 0 : diff);
    }
}


// ─── Shared helpers ───────────────────────────────────────────────────

function set_status_indicator(frm) {
    const map = {
        "Draft":            "gray",
        "Pending Approval": "orange",
        "Approved":         "green",
        "Rejected":         "red",
        "Returned":         "blue",
        "Cancelled":        "gray",
    };
    const color = map[frm.doc.status] || "gray";
    frm.page.set_indicator(frm.doc.status, color);
}

function can_approve(frm, doctype) {
    // Manager ditentukan dari field manager pada dokumen
    // HR Manager bisa approve semua
    return frappe.user.has_role("HR Manager") || frappe.user.has_role("Department Manager");
}

function prompt_approval(frm, action, callback) {
    frappe.prompt(
        { label: "Catatan (opsional)", fieldtype: "Small Text", fieldname: "notes" },
        ({ notes }) => callback(notes || ""),
        "Konfirmasi Persetujuan",
        "Setujui"
    );
}

function prompt_rejection(frm, callback) {
    frappe.prompt(
        { label: "Alasan Penolakan", fieldtype: "Small Text", fieldname: "notes", reqd: 1 },
        ({ notes }) => callback(notes),
        "Konfirmasi Penolakan",
        "Tolak"
    );
}

function autofill_employee(frm) {
    frappe.call({
        method: "frappe.client.get_value",
        args: {
            doctype: "Employee",
            filters: { user_id: frappe.session.user },
            fieldname: "name",
        },
        callback: (r) => {
            if (r.message) frm.set_value("employee", r.message.name);
        },
    });
}
