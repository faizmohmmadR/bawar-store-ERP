# Replace partial barcode uniques (unsupported on MySQL) with plain UNIQUE.
# Multiple NULL barcodes remain allowed on MySQL/SQLite/Postgres.

from django.conf import settings
from django.db import migrations, models


OLD_PRODUCT = models.UniqueConstraint(
    fields=('barcode',),
    condition=models.Q(('barcode__isnull', False)),
    name='uniq_product_barcode',
)
OLD_PACKAGING = models.UniqueConstraint(
    fields=('barcode',),
    condition=models.Q(('barcode__isnull', False)),
    name='uniq_product_packaging_barcode',
)
NEW_PRODUCT = models.UniqueConstraint(fields=('barcode',), name='uniq_product_barcode')
NEW_PACKAGING = models.UniqueConstraint(
    fields=('barcode',),
    name='uniq_product_packaging_barcode',
)


def _constraint_exists(schema_editor, table: str, name: str) -> bool:
    connection = schema_editor.connection
    with connection.cursor() as cursor:
        vendor = connection.vendor
        if vendor == 'mysql':
            cursor.execute(
                """
                SELECT 1 FROM information_schema.table_constraints
                WHERE constraint_schema = DATABASE()
                  AND table_name = %s
                  AND constraint_name = %s
                LIMIT 1
                """,
                [table, name],
            )
            if cursor.fetchone():
                return True
            # Django may have created an index-only unique
            cursor.execute(
                """
                SELECT 1 FROM information_schema.statistics
                WHERE table_schema = DATABASE()
                  AND table_name = %s
                  AND index_name = %s
                LIMIT 1
                """,
                [table, name],
            )
            return cursor.fetchone() is not None
        if vendor == 'sqlite':
            cursor.execute(f'PRAGMA index_list("{table}")')
            return any(row[1] == name for row in cursor.fetchall())
        # postgres / others
        cursor.execute(
            """
            SELECT 1 FROM pg_constraint
            WHERE conname = %s
            LIMIT 1
            """,
            [name],
        )
        return cursor.fetchone() is not None


def forwards(apps, schema_editor):
    Product = apps.get_model('api', 'Product')
    ProductPackaging = apps.get_model('api', 'ProductPackaging')

    for model, old, new in (
        (Product, OLD_PRODUCT, NEW_PRODUCT),
        (ProductPackaging, OLD_PACKAGING, NEW_PACKAGING),
    ):
        table = model._meta.db_table
        if _constraint_exists(schema_editor, table, old.name):
            schema_editor.remove_constraint(model, old)
        if not _constraint_exists(schema_editor, table, new.name):
            schema_editor.add_constraint(model, new)


def backwards(apps, schema_editor):
    Product = apps.get_model('api', 'Product')
    ProductPackaging = apps.get_model('api', 'ProductPackaging')

    for model, old, new in (
        (Product, OLD_PRODUCT, NEW_PRODUCT),
        (ProductPackaging, OLD_PACKAGING, NEW_PACKAGING),
    ):
        table = model._meta.db_table
        if _constraint_exists(schema_editor, table, new.name):
            schema_editor.remove_constraint(model, new)
        # MySQL cannot recreate partial uniques — skip there.
        if schema_editor.connection.vendor == 'mysql':
            continue
        if not _constraint_exists(schema_editor, table, old.name):
            schema_editor.add_constraint(model, old)


class Migration(migrations.Migration):

    dependencies = [
        ('api', '0001_initial'),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.SeparateDatabaseAndState(
            state_operations=[
                migrations.RemoveConstraint(
                    model_name='product',
                    name='uniq_product_barcode',
                ),
                migrations.RemoveConstraint(
                    model_name='productpackaging',
                    name='uniq_product_packaging_barcode',
                ),
                migrations.AddConstraint(
                    model_name='product',
                    constraint=NEW_PRODUCT,
                ),
                migrations.AddConstraint(
                    model_name='productpackaging',
                    constraint=NEW_PACKAGING,
                ),
            ],
            database_operations=[
                migrations.RunPython(forwards, backwards),
            ],
        ),
    ]
