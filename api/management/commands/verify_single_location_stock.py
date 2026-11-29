"""Create purchase → sale entries without warehouse fields and verify stock math."""
from __future__ import annotations

from datetime import timedelta
from decimal import Decimal
from types import SimpleNamespace

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.db import transaction
from django.db.models import Sum
from django.utils import timezone

from api.models.data.inventory_ledger import InventoryBalance
from api.models.data.product_packaging import ProductPackaging
from api.models.data.products import Product
from api.models.data.uom import UnitCategory, UnitOfMeasure
from api.models.data.vendors import Vendor
from api.serializers.data.purchases import PurchaseSerializer
from api.serializers.data.sales import SalesSerializer
from api.services.inventory.engine import get_default_warehouse
from api.services.inventory.positions import aggregate_balance_positions, serialize_position


class Command(BaseCommand):
    help = 'Verify single-location inventory: purchase and sale without warehouse input'

    def handle(self, *args, **options):
        with transaction.atomic():
            ok = self._run()
            transaction.set_rollback(True)
        if not ok:
            raise SystemExit(1)
        self.stdout.write(self.style.SUCCESS('Single-location stock flow OK (rolled back)'))

    def _request(self, user, method='POST'):
        return SimpleNamespace(user=user, method=method, query_params={})

    def _run(self) -> bool:
        wh = get_default_warehouse()
        self.stdout.write(f'Internal location: {wh.code} (hidden from UI/API)')

        User = get_user_model()
        user = User.objects.filter(is_superuser=True).first() or User.objects.first()
        if user is None:
            user = User.objects.create_superuser('stock_verify', 'verify@example.com', 'verify-pass')
        request = self._request(user)

        cat, _ = UnitCategory.objects.get_or_create(
            code=UnitCategory.CODE_COUNT, defaults={'name': 'Count'},
        )
        uom, _ = UnitOfMeasure.objects.get_or_create(
            code='piece-verify',
            defaults={
                'name': 'Piece',
                'symbol': 'pc',
                'category': cat,
                'is_category_reference': True,
                'ratio_to_reference': 1,
                'decimal_places': 0,
            },
        )
        vendor, _ = Vendor.objects.get_or_create(name='Verify Vendor', defaults={'is_active': True})
        product, _ = Product.objects.update_or_create(
            sku='VERIFY-SL-1',
            defaults={
                'name': 'Single Location Verify Item',
                'base_uom': uom,
                'track_inventory': True,
                'track_expiry': True,
                'is_active': True,
                'reorder_level': 5,
            },
        )
        pack, _ = ProductPackaging.objects.update_or_create(
            product=product,
            name='Piece',
            defaults={
                'uom': uom,
                'qty_in_base': 1,
                'is_base': True,
                'for_purchase': True,
                'for_sale': True,
                'for_stock': True,
                'is_default_purchase': True,
                'is_default_sale': True,
                'is_active': True,
            },
        )

        today = timezone.localdate()
        expiry = (today + timedelta(days=90)).isoformat()

        purchase_payload = {
            'transaction_type': 'paid',
            'vendor': vendor.id,
            'purchase_date': f'{today.isoformat()}T12:00:00',
            'currency': 1,
            'exchange_rate': 1,
            'status': 'received',
            'notes': 'single-location verify purchase',
            'items': [
                {
                    'product': product.id,
                    'packaging': pack.id,
                    'quantity': 20,
                    'conversion_factor': 1,
                    'price_per_unit': '10.00',
                    'profit_percent': 20,
                    'sale_price': '12.00',
                    'expiry_date': expiry,
                    'lot_number': 'VERIFY-LOT-1',
                },
            ],
        }
        purchase_ser = PurchaseSerializer(data=purchase_payload, context={'request': request})
        if not purchase_ser.is_valid():
            self.stderr.write(f'Purchase invalid: {purchase_ser.errors}')
            return False
        if purchase_ser.validated_data.get('warehouse') != wh:
            self.stderr.write('Purchase did not auto-bind default location')
            return False
        purchase = purchase_ser.save()
        purchase_data = PurchaseSerializer(purchase, context={'request': request}).data
        if 'warehouse' in purchase_data or 'warehouse_name' in purchase_data:
            self.stderr.write('Purchase API still returns warehouse fields')
            return False
        self.stdout.write(f'Purchase #{purchase.id} created (no warehouse in payload)')

        on_hand = (
            InventoryBalance.objects.filter(product=product)
            .aggregate(total=Sum('quantity_on_hand'))['total']
            or 0
        )
        if Decimal(str(on_hand)) != Decimal('20'):
            self.stderr.write(f'Expected on-hand 20 after purchase, got {on_hand}')
            return False

        positions = aggregate_balance_positions(
            InventoryBalance.objects.filter(product=product),
        )
        if len(positions) != 1:
            self.stderr.write(f'Expected 1 product position, got {len(positions)}')
            return False
        if positions[0].get('warehouse') is not None:
            self.stderr.write('Position still exposes warehouse')
            return False

        position_payload = serialize_position(positions[0], request)
        if 'warehouse' in position_payload or 'warehouse_name' in position_payload:
            self.stderr.write('Serialized position still returns warehouse fields')
            return False

        sale_payload = {
            'transaction_type': 'paid',
            'customer': None,
            'sale_date': f'{today.isoformat()}T13:00:00',
            'currency': 1,
            'status': 'delivered',
            'discount_percentage': 0,
            'total_amount': '60.00',
            'notes': 'single-location verify sale',
            'sales_items': [
                {
                    'product': product.id,
                    'packaging': pack.id,
                    'quantity': 5,
                    'conversion_factor': 1,
                    'sell_price': '12.00',
                },
            ],
        }
        sale_ser = SalesSerializer(data=sale_payload, context={'request': request})
        if not sale_ser.is_valid():
            self.stderr.write(f'Sale invalid: {sale_ser.errors}')
            return False
        sale = sale_ser.save()
        sale_data = SalesSerializer(sale, context={'request': request}).data
        if 'warehouse' in sale_data or 'warehouse_name' in sale_data:
            self.stderr.write('Sale API still returns warehouse fields')
            return False
        self.stdout.write(f'Sale #{sale.id} created (no warehouse in payload)')

        on_hand_after = (
            InventoryBalance.objects.filter(product=product)
            .aggregate(total=Sum('quantity_on_hand'))['total']
            or 0
        )
        if Decimal(str(on_hand_after)) != Decimal('15'):
            self.stderr.write(f'Expected on-hand 15 after sale, got {on_hand_after}')
            return False

        self.stdout.write(f'On hand after sale: {on_hand_after} (purchase 20 − sale 5)')
        return True
