import frappe
from frappe.model.document import Document

class VehicleEntry(Document):

    def validate(self):
        if self.docstatus == 0:
            self.status = "Draft"
        elif self.docstatus == 2:
            self.status = "Cancelled"
        elif self.docstatus == 1:
            self.update_status_from_linked_docs()

        
        #frappe.rename_doc("Vehicle Entry", '555', '666')
        
        get_list_test= frappe.get_list('Vehicle Entry', pluck = 'name')

        frappe.throw(get_list_test)

    def on_submit(self):
        self.status = "To Availability and To Price"
        self.update_status_from_linked_docs()

    def on_cancel(self):
        self.status = "Cancelled"
        if self.chassis_number:
            update_related_docs_status(self.chassis_number, "Cancelled")

    def update_status_from_linked_docs(self):
        if self.docstatus != 1:
            return

        avail_cancelled = frappe.db.exists("Vehicle Availability", {
            "chassis_number": self.chassis_number, "docstatus": 2
        })
        price_cancelled = frappe.db.exists("Vehicle Price", {
            "chassis_number": self.chassis_number, "docstatus": 2
        })

        avail_submitted = frappe.db.exists("Vehicle Availability", {
            "chassis_number": self.chassis_number, "docstatus": 1
        })
        price_submitted = frappe.db.exists("Vehicle Price", {
            "chassis_number": self.chassis_number, "docstatus": 1
        })

        # Check for draft (not submitted/cancelled) Vehicle Availability
        avail_draft = frappe.db.exists("Vehicle Availability", {
            "chassis_number": self.chassis_number, "docstatus": 0
        })
        price_draft = frappe.db.exists("Vehicle Price", {
            "chassis_number": self.chassis_number, "docstatus": 0
        })

        avail_exists = avail_submitted or avail_draft
        price_exists = price_submitted or price_draft

        if avail_submitted and price_submitted:
            self.status = "Completed"

        elif price_submitted and not avail_submitted:
            if avail_cancelled:
                self.status = "Pending Availability"
            else:
                self.status = "To Availability"

        elif avail_submitted and not price_submitted:
            if price_cancelled:
                self.status = "Pending Price"
            else:
                self.status = "To Price"

        elif avail_cancelled and price_cancelled:
            self.status = "To Availability and To Price"

        elif avail_cancelled and not price_exists:
            self.status = "To Availability and To Price"

        elif price_cancelled and not avail_exists:
            self.status = "To Availability and To Price"

        elif avail_cancelled and price_submitted:
            self.status = "To Availability"

        elif price_cancelled and avail_submitted:
            self.status = "To Price"

        else:
            self.status = "To Availability and To Price"
        
        
def update_vehicle_entry_status(doc):
    """Update Vehicle Entry status when linked docs change"""
    if hasattr(doc, 'chassis_number') and doc.chassis_number: # checks if chassis_number exists and is not None or empty

        vehicle_entry_doc = frappe.db.get_value("Vehicle Entry", 
            {"chassis_number": doc.chassis_number}, ["name", "docstatus"], as_dict=True)
        
        if vehicle_entry_doc:

            if vehicle_entry_doc.docstatus == 2:
                update_related_docs_status(doc.chassis_number, "Cancelled")

            elif vehicle_entry_doc.docstatus == 1:
                ve_doc = frappe.get_doc("Vehicle Entry", vehicle_entry_doc.name)
                old_status = ve_doc.status
                ve_doc.update_status_from_linked_docs()
                
                if old_status != ve_doc.status:
                    ve_doc.db_set("status", ve_doc.status)
                    update_related_docs_status(doc.chassis_number, ve_doc.status)

                    frappe.db.commit()


def update_related_docs_status(chassis_number, new_status):
    """Update status in Vehicle Availability and Vehicle Price to keep them in sync"""
    frappe.db.sql("""
        UPDATE `tabVehicle Availability` 
        SET status = %s 
        WHERE chassis_number = %s
    """, (new_status, chassis_number))
    
    frappe.db.sql("""
        UPDATE `tabVehicle Price` 
        SET status = %s 
        WHERE chassis_number = %s
    """, (new_status, chassis_number))

    frappe.db.sql("""
        UPDATE `tabVehicle Entry` 
        SET status = %s 
        WHERE chassis_number = %s
    """, (new_status, chassis_number))

    frappe.db.commit()
