from django.db import migrations


def add_more_examples(apps, schema_editor):
    Product = apps.get_model('pharma', 'Product')
    database = schema_editor.connection.alias
    examples = [
        {
            'name': 'Pansements adhésifs',
            'category': 'Premiers soins',
            'description': 'Assortiment de pansements pour compléter une trousse de premiers soins.',
            'icon': '✚',
        },
        {
            'name': 'Compresses stériles',
            'category': 'Premiers soins',
            'description': 'Compresses pour compléter une trousse. Demandez conseil au pharmacien pour leur utilisation.',
            'icon': '▦',
        },
        {
            'name': 'Masques de protection',
            'category': 'Hygiène',
            'description': 'Vérifiez le type de masque et les consignes d’utilisation sur son emballage.',
            'icon': '◈',
        },
        {
            'name': 'Sérum physiologique',
            'category': 'Santé au quotidien',
            'description': 'Solution physiologique à utiliser selon les indications figurant sur l’emballage.',
            'icon': '◉',
        },
        {
            'name': 'Crème hydratante',
            'category': 'Soins du corps',
            'description': 'Soin hydratant pour le visage ou le corps, selon la formule et les ingrédients.',
            'icon': '♡',
        },
        {
            'name': 'Lingettes bébé',
            'category': 'Maman & bébé',
            'description': 'Lingettes nettoyantes pour bébé. Vérifiez les ingrédients et précautions d’emploi.',
            'icon': '⌁',
        },
    ]
    for product in examples:
        Product.objects.using(database).get_or_create(name=product['name'], defaults=product)


class Migration(migrations.Migration):
    dependencies = [
        ('pharma', '0006_product'),
    ]

    operations = [
        migrations.RunPython(add_more_examples, migrations.RunPython.noop),
    ]
