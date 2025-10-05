# Copyright (c) 2025, Raisul Islam and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.query_builder import DocType, functions as fn
from pypika.terms import Case


def execute(filters=None):
    columns = get_columns()
    data = get_data(filters)
    summary = get_summary_data(filters)
    return columns, data, None, None, summary


def get_columns():
    return [
        {"fieldname": "chassis_number", "label": _("Chassis Number"), "fieldtype": "Link", "options": "Vehicle Entry", "width": 150},
        {"fieldname": "car_model", "label": _("Car Model"), "fieldtype": "Data", "width": 120},
        {"fieldname": "model_year", "label": _("Model Year"), "fieldtype": "Int", "width": 100},
        {"fieldname": "shape", "label": _("Shape"), "fieldtype": "Data", "width": 100},
        {"fieldname": "auction_grade", "label": _("Auction Grade"), "fieldtype": "Data", "width": 120},
        {"fieldname": "color", "label": _("Color"), "fieldtype": "Data", "width": 100},
        {"fieldname": "mileage", "label": _("Mileage"), "fieldtype": "Data", "width": 100},
        {"fieldname": "cc", "label": _("CC"), "fieldtype": "Data", "width": 80},
        {"fieldname": "seat_capacity", "label": _("Seat Capacity"), "fieldtype": "Int", "width": 100},
        {"fieldname": "country_of_origin", "label": _("Country"), "fieldtype": "Data", "width": 120},
        {"fieldname": "availability_status", "label": _("Availability"), "fieldtype": "Data", "width": 130},
        {"fieldname": "company_price", "label": _("Company Price"), "fieldtype": "Currency", "width": 120},
        {"fieldname": "customer_price", "label": _("Customer Price"), "fieldtype": "Currency", "width": 120},
        {"fieldname": "sale_price", "label": _("Sale Price"), "fieldtype": "Currency", "width": 120},
        {"fieldname": "other_amount", "label": _("Other Amount"), "fieldtype": "Currency", "width": 120},
        {"fieldname": "grand_total", "label": _("Grand Total"), "fieldtype": "Currency", "width": 120},
        {"fieldname": "overall_status", "label": _("Status"), "fieldtype": "Data", "width": 120},
    ]


def get_data(filters):
    VehicleEntry = DocType("Vehicle Entry")
    VehicleAvailability = DocType("Vehicle Availability")
    VehiclePrice = DocType("Vehicle Price")

    query = (
        frappe.qb.from_(VehicleEntry)
        .left_join(VehicleAvailability).on(
            (VehicleEntry.chassis_number == VehicleAvailability.chassis_number)
            & (VehicleAvailability.docstatus == 1)
        )
        .left_join(VehiclePrice).on(
            (VehicleEntry.chassis_number == VehiclePrice.chassis_number)
            & (VehiclePrice.docstatus == 1)
        )
        .select(
            VehicleEntry.chassis_number,
            VehicleEntry.car_model,
            VehicleEntry.model_year,
            VehicleEntry.shape,
            VehicleEntry.auction_grade,
            VehicleEntry.color,
            VehicleEntry.mileage,
            VehicleEntry.cc,
            VehicleEntry.seat_capacity,
            VehicleEntry.country_of_origin,
            VehicleAvailability.availability_status.as_("availability_status"),
            VehiclePrice.company_price.as_("company_price"),
            VehiclePrice.customer_price.as_("customer_price"),
            VehiclePrice.sale_price.as_("sale_price"),
            VehiclePrice.total_amount.as_("other_amount"),
            VehiclePrice.grand_total.as_("grand_total"),
            (
                Case()
                .when(VehicleEntry.docstatus == 2, "Cancelled")
                .else_(VehicleEntry.status)
            ).as_("overall_status"),
        )
        .where(VehicleEntry.docstatus.isin([0, 1]))
        .orderby(VehicleEntry.creation, order=frappe.qb.desc)
    )

    # Dynamic filters
    if filters:
        if filters.get("chassis_number"):
            query = query.where(
                VehicleEntry.chassis_number.isin(filters["chassis_number"])
                if isinstance(filters["chassis_number"], list)
                else VehicleEntry.chassis_number == filters["chassis_number"]
            )
        if filters.get("car_model"):
            query = query.where(
                VehicleEntry.car_model.isin(filters["car_model"])
                if isinstance(filters["car_model"], list)
                else VehicleEntry.car_model == filters["car_model"]
            )
        if filters.get("model_year"):
            query = query.where(VehicleEntry.model_year == filters["model_year"])
        if filters.get("shape"):
            query = query.where(VehicleEntry.shape == filters["shape"])
        if filters.get("auction_grade"):
            query = query.where(VehicleEntry.auction_grade == filters["auction_grade"])
        if filters.get("color"):
            query = query.where(
                VehicleEntry.color.isin(filters["color"])
                if isinstance(filters["color"], list)
                else VehicleEntry.color == filters["color"]
            )
        if filters.get("country_of_origin"):
            query = query.where(VehicleEntry.country_of_origin == filters["country_of_origin"])
        if filters.get("availability_status"):
            query = query.where(VehicleAvailability.availability_status == filters["availability_status"])
        if filters.get("status"):
            if filters["status"] == "Cancelled":
                query = query.where(VehicleEntry.docstatus == 2)
            else:
                query = query.where(
                    (VehicleEntry.status == filters["status"])
                    & (VehicleEntry.docstatus != 2)
                )

    return query.run(as_dict=True)


def get_summary_data(filters):
    VehicleEntry = DocType("Vehicle Entry")
    VehicleAvailability = DocType("Vehicle Availability")

    query = (
        frappe.qb.from_(VehicleEntry)
        .left_join(VehicleAvailability).on(
            (VehicleEntry.chassis_number == VehicleAvailability.chassis_number)
            & (VehicleAvailability.docstatus == 1)
        )
        .select(
            fn.Count("*").as_("total_vehicles"),
            fn.Sum(Case().when(VehicleAvailability.availability_status == "Port", 1).else_(0)).as_("port_count"),
            fn.Sum(Case().when(VehicleAvailability.availability_status == "Showroom", 1).else_(0)).as_("showroom_count"),
            fn.Sum(Case().when(VehicleAvailability.availability_status == "Warehouse", 1).else_(0)).as_("warehouse_count"),
        )
        .where(VehicleEntry.docstatus.isin([0, 1]))
    )

    # Apply same filters as get_data
    if filters:
        if filters.get("chassis_number"):
            query = query.where(
                VehicleEntry.chassis_number.isin(filters["chassis_number"])
                if isinstance(filters["chassis_number"], list)
                else VehicleEntry.chassis_number == filters["chassis_number"]
            )
        if filters.get("car_model"):
            query = query.where(
                VehicleEntry.car_model.isin(filters["car_model"])
                if isinstance(filters["car_model"], list)
                else VehicleEntry.car_model == filters["car_model"]
            )
        if filters.get("model_year"):
            query = query.where(VehicleEntry.model_year == filters["model_year"])
        if filters.get("shape"):
            query = query.where(VehicleEntry.shape == filters["shape"])
        if filters.get("auction_grade"):
            query = query.where(VehicleEntry.auction_grade == filters["auction_grade"])
        if filters.get("color"):
            query = query.where(
                VehicleEntry.color.isin(filters["color"])
                if isinstance(filters["color"], list)
                else VehicleEntry.color == filters["color"]
            )
        if filters.get("country_of_origin"):
            query = query.where(VehicleEntry.country_of_origin == filters["country_of_origin"])
        if filters.get("availability_status"):
            query = query.where(VehicleAvailability.availability_status == filters["availability_status"])
        if filters.get("status"):
            if filters["status"] == "Cancelled":
                query = query.where(VehicleEntry.docstatus == 2)
            else:
                query = query.where(
                    (VehicleEntry.status == filters["status"])
                    & (VehicleEntry.docstatus != 2)
                )

    result = query.run(as_dict=True)
    counts = result[0] if result else {}

    return [
        {"value": counts.get("total_vehicles", 0), "label": "Total Vehicles", "indicator": "Blue", "datatype": "Int"},
        {"value": counts.get("port_count", 0), "label": "In Port", "indicator": "Blue", "datatype": "Int"},
        {"value": counts.get("showroom_count", 0), "label": "In Showroom", "indicator": "Green", "datatype": "Int"},
        {"value": counts.get("warehouse_count", 0), "label": "In Warehouse", "indicator": "Orange", "datatype": "Int"},
    ]
