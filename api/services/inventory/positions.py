"""Stock positions: one logical row per product (single inventory location)."""
from __future__ import annotations

from collections import defaultdict
from decimal import Decimal

from api.services.inventory.display import packaging_breakdown
from api.services.uom.conversion import d, quantize


def aggregate_balance_positions(queryset):
    """
    Collapse lot-level InventoryBalance rows into one position per product.

    Returns a list of dicts ready for API serialization (sorted by alert, then name).
    """
    balances = list(
        queryset.select_related('product', 'product__base_uom', 'warehouse')
        .prefetch_related('product__packagings')
    )
    if not balances:
        return []

    grouped = defaultdict(list)
    for balance in balances:
        grouped[balance.product_id].append(balance)

    def _alert_rank(on_hand: Decimal, product) -> int:
        """Lower = show first: out → critical → reorder → ok."""
        reorder = d(getattr(product, 'reorder_level', 0) or 0)
        minimum = d(getattr(product, 'min_stock_level', 0) or 0)
        if on_hand <= 0:
            return 0
        if minimum > 0 and on_hand <= minimum:
            return 1
        if reorder > 0 and on_hand <= reorder:
            return 2
        return 3

    positions = []
    for product_id, rows in grouped.items():
        product = rows[0].product
        on_hand = sum((d(r.quantity_on_hand) for r in rows), Decimal('0'))
        reserved = sum((d(r.quantity_reserved) for r in rows), Decimal('0'))
        value_sum = sum(
            (d(r.quantity_on_hand) * d(r.average_cost) for r in rows),
            Decimal('0'),
        )
        avg_cost = quantize(value_sum / on_hand) if on_hand > 0 else Decimal('0')
        packs = [
            p for p in product.packagings.all()
            if getattr(p, 'deleted_at', None) is None
        ]
        positions.append({
            'id': max(r.id for r in rows),
            'product': product_id,
            'warehouse': None,
            'lot': None,
            'lot_count': len(rows),
            'quantity_on_hand': on_hand,
            'quantity_reserved': reserved,
            'quantity_available': on_hand - reserved,
            'average_cost': avg_cost,
            'product_obj': product,
            'warehouse_obj': None,
            'packaging_breakdown': packaging_breakdown(on_hand, packs),
            'alert_rank': _alert_rank(on_hand, product),
        })

    positions.sort(
        key=lambda p: (p['alert_rank'], (p['product_obj'].name or '').lower()),
    )
    return positions


def serialize_position(position, request=None):
    from api.serializers.data.products import serialize_product

    return {
        'id': position['id'],
        'product': position['product'],
        'lot': None,
        'lot_count': position['lot_count'],
        'quantity_on_hand': str(position['quantity_on_hand']),
        'quantity_reserved': str(position['quantity_reserved']),
        'quantity_available': str(position['quantity_available']),
        'average_cost': str(position['average_cost']),
        'product_details': serialize_product(position['product_obj'], request),
        'packaging_breakdown': [
            {
                'packaging_id': row['packaging_id'],
                'name': row['name'],
                'qty_in_base': str(row['qty_in_base']),
                'count': str(row['count']),
            }
            for row in position['packaging_breakdown']
        ],
    }
