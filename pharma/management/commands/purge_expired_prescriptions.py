from django.core.management.base import BaseCommand
from django.utils import timezone

from pharma.models import PrescriptionDocument


class Command(BaseCommand):
    help = 'Supprime les photos d’ordonnance arrivées à expiration.'

    def handle(self, *args, **options):
        expired = PrescriptionDocument.objects.filter(expires_at__lte=timezone.now())
        deleted_count = 0
        for document in expired.iterator():
            document.delete()
            deleted_count += 1
        self.stdout.write(self.style.SUCCESS(
            f'{deleted_count} photo(s) d’ordonnance expirée(s) supprimée(s).'
        ))
