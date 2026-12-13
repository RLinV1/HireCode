from .availability import available_units, summarize_availability


def get_warehouse_availability(stock, warehouse):
    return {"items": [
        {"sku": position.sku, "available": available_units(position)}
        for position in stock
        if position.warehouse == warehouse
    ]}


def get_availability_summary(stock):
    return {"items": summarize_availability(stock)}
