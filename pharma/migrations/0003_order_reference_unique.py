import uuid

from django.db import migrations, models


def populate_order_references(apps, schema_editor):
    OrderRequest = apps.get_model('pharma', 'OrderRequest')
    database = schema_editor.connection.alias
    for order in OrderRequest.objects.using(database).filter(reference__isnull=True).iterator():
        OrderRequest.objects.using(database).filter(pk=order.pk).update(reference=uuid.uuid4())


class Migration(migrations.Migration):
    dependencies = [
        ('pharma', '0002_contactmessage_orderrequest_reference'),
    ]

    operations = [
        migrations.RunPython(populate_order_references, migrations.RunPython.noop),
        migrations.AlterField(
            model_name='orderrequest',
            name='reference',
            field=models.UUIDField(
                default=uuid.uuid4,
                editable=False,
                unique=True,
                verbose_name='référence de suivi',
            ),
        ),
    ]
