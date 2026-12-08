import uuid
from datetime import timedelta
from pathlib import Path

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.core.validators import FileExtensionValidator, MaxValueValidator, MinValueValidator
from django.db.models.signals import post_delete
from django.dispatch import receiver
from django.utils import timezone
from django.utils.translation import gettext_lazy as _

from .storage import private_prescription_storage

PRESCRIPTION_ALLOWED_EXTENSIONS = ('jpg', 'jpeg', 'png', 'webp')


def validate_prescription_size(uploaded_file):
    if uploaded_file.size > 8 * 1024 * 1024:
        raise ValidationError(_('La photo de l’ordonnance ne doit pas dépasser 8 Mo.'))


def prescription_upload_to(instance, filename):
    extension = Path(filename).suffix.lower()
    return f'prescriptions/{uuid.uuid4().hex}{extension}'


def prescription_expiry():
    retention_days = getattr(settings, 'PRESCRIPTION_RETENTION_DAYS', 30)
    return timezone.now() + timedelta(days=retention_days)


class Pharmacy(models.Model):
    name = models.CharField(_('nom de la pharmacie'), max_length=160)
    address = models.CharField(_('adresse'), max_length=240)
    city = models.CharField(_('ville'), max_length=80)
    phone = models.CharField(_('téléphone'), max_length=30, blank=True)
    latitude = models.FloatField(
        _('latitude'),
        validators=[MinValueValidator(27.5), MaxValueValidator(36.1)],
    )
    longitude = models.FloatField(
        _('longitude'),
        validators=[MinValueValidator(-13.6), MaxValueValidator(-0.7)],
    )
    opening_hours = models.CharField(_('horaires habituels'), max_length=200, blank=True)
    on_call_start = models.DateTimeField(_('début de garde'), blank=True, null=True)
    on_call_end = models.DateTimeField(_('fin de garde'), blank=True, null=True)
    is_verified = models.BooleanField(_('pharmacie vérifiée'), default=False)
    is_active = models.BooleanField(_('active'), default=True)
    updated_at = models.DateTimeField(_('dernière mise à jour'), auto_now=True)

    class Meta:
        ordering = ['city', 'name']
        verbose_name = _('pharmacie partenaire')
        verbose_name_plural = _('pharmacies partenaires')

    def __str__(self):
        return f'{self.name} — {self.city}'

    def clean(self):
        super().clean()
        if bool(self.on_call_start) != bool(self.on_call_end):
            raise ValidationError(_('Renseignez le début et la fin de la garde.'))
        if self.on_call_start and self.on_call_end and self.on_call_end <= self.on_call_start:
            raise ValidationError(_('La fin de garde doit être après son début.'))


class PharmacyMembership(models.Model):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        verbose_name=_('compte du pharmacien'),
        related_name='pharmacy_membership',
        on_delete=models.CASCADE,
    )
    pharmacy = models.ForeignKey(
        Pharmacy,
        verbose_name=_('pharmacie'),
        related_name='memberships',
        on_delete=models.CASCADE,
    )
    is_approved = models.BooleanField(_('accès approuvé par l’administrateur'), default=False)

    class Meta:
        verbose_name = _('accès pharmacien')
        verbose_name_plural = _('accès pharmaciens')

    def __str__(self):
        return f'{self.user} — {self.pharmacy}'


class OrderRequest(models.Model):
    class Status(models.TextChoices):
        NEW = 'new', _('Nouvelle')
        CONTACTED = 'contacted', _('Contactée')
        COMPLETED = 'completed', _('Terminée')

    class PaymentMethod(models.TextChoices):
        CASH = 'cash', _('Paiement à la livraison')

    class PaymentStatus(models.TextChoices):
        UNPAID = 'unpaid', _('Non payée')
        PAID = 'paid', _('Payée')

    reference = models.UUIDField(
        _('référence de suivi'),
        default=uuid.uuid4,
        editable=False,
        unique=True,
    )
    customer_name = models.CharField(_('nom complet'), max_length=120)
    phone = models.CharField(_('téléphone'), max_length=30)
    address = models.CharField(_('adresse de livraison'), max_length=240)
    medicines = models.TextField(_('produits souhaités'), max_length=1200)
    notes = models.TextField(_('informations complémentaires'), blank=True, max_length=1200)
    customer_email = models.EmailField(_('e-mail du client'), blank=True)
    total = models.DecimalField(
        _('total (MAD)'),
        max_digits=10,
        decimal_places=2,
        blank=True,
        null=True,
    )
    pharmacy_name = models.CharField(_('pharmacie choisie'), max_length=160, blank=True)
    pharmacy_address = models.CharField(_('adresse de la pharmacie choisie'), max_length=240, blank=True)
    pharmacy = models.ForeignKey(
        Pharmacy,
        verbose_name=_('pharmacie partenaire'),
        related_name='orders',
        blank=True,
        null=True,
        on_delete=models.SET_NULL,
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        verbose_name=_('compte client'),
        related_name='order_requests',
        blank=True,
        null=True,
        on_delete=models.SET_NULL,
    )
    status = models.CharField(
        _('statut'),
        max_length=12,
        choices=Status.choices,
        default=Status.NEW,
    )
    payment_method = models.CharField(
        _('mode de paiement'),
        max_length=16,
        choices=PaymentMethod.choices,
        blank=True,
    )
    payment_status = models.CharField(
        _('statut du paiement'),
        max_length=12,
        choices=PaymentStatus.choices,
        default=PaymentStatus.UNPAID,
    )
    created_at = models.DateTimeField(_('date de la demande'), auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name = _('demande de commande')
        verbose_name_plural = _('demandes de commande')

    def __str__(self):
        return f'{self.customer_name} — {self.created_at:%d/%m/%Y %H:%M}'


class ContactMessage(models.Model):
    name = models.CharField(_('nom complet'), max_length=120)
    email = models.EmailField(_('adresse e-mail'))
    subject = models.CharField(_('sujet'), max_length=120)
    message = models.TextField(_('message'), max_length=2000)
    created_at = models.DateTimeField(_('date du message'), auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name = _('message de contact')
        verbose_name_plural = _('messages de contact')

    def __str__(self):
        return f'{self.subject} — {self.name}'


class Product(models.Model):
    name = models.CharField(_('nom du produit'), max_length=150, unique=True)
    name_en = models.CharField(_('nom anglais'), max_length=150, blank=True)
    name_ar = models.CharField(_('nom arabe'), max_length=150, blank=True)
    category = models.CharField(_('catégorie'), max_length=80)
    category_en = models.CharField(_('catégorie anglaise'), max_length=80, blank=True)
    category_ar = models.CharField(_('catégorie arabe'), max_length=80, blank=True)
    description = models.TextField(_('description'), max_length=500)
    description_en = models.TextField(_('description anglaise'), max_length=500, blank=True)
    description_ar = models.TextField(_('description arabe'), max_length=500, blank=True)
    icon = models.CharField(_('icône'), max_length=8, default='✚')
    image = models.CharField(
        _('illustration du produit'),
        max_length=180,
        blank=True,
        help_text=_('Chemin vers une image du dossier static/pharma, par exemple pharma/images/products/sunscreen.svg.'),
    )
    price = models.DecimalField(
        _('prix (MAD)'),
        max_digits=8,
        decimal_places=2,
        blank=True,
        null=True,
    )
    stock = models.PositiveIntegerField(_('stock'), default=20)
    photo = models.ImageField(_('photo du produit'), upload_to='products/', blank=True)
    is_active = models.BooleanField(_('visible dans le catalogue'), default=True)
    created_at = models.DateTimeField(_('date de création'), auto_now_add=True)
    updated_at = models.DateTimeField(_('dernière modification'), auto_now=True)

    class Meta:
        ordering = ['category', 'name']
        verbose_name = _('produit')
        verbose_name_plural = _('produits')

    def __str__(self):
        return self.name

    @property
    def can_purchase(self):
        return self.is_active and self.price is not None and self.stock > 0


class PharmacyInventory(models.Model):
    pharmacy = models.ForeignKey(
        Pharmacy,
        verbose_name=_('pharmacie'),
        related_name='inventory',
        on_delete=models.CASCADE,
    )
    product = models.ForeignKey(
        Product,
        verbose_name=_('produit'),
        related_name='pharmacy_inventory',
        on_delete=models.CASCADE,
    )
    stock = models.PositiveIntegerField(_('stock'), default=0)
    is_available = models.BooleanField(_('disponible'), default=True)
    updated_at = models.DateTimeField(_('dernière mise à jour'), auto_now=True)

    class Meta:
        ordering = ['product__name']
        constraints = [
            models.UniqueConstraint(fields=('pharmacy', 'product'), name='unique_pharmacy_product_inventory'),
        ]
        verbose_name = _('stock de pharmacie')
        verbose_name_plural = _('stocks de pharmacie')

    def __str__(self):
        return f'{self.pharmacy} — {self.product}: {self.stock}'


class GenericAlternative(models.Model):
    source_product = models.ForeignKey(
        Product,
        verbose_name=_('produit de référence'),
        related_name='generic_alternatives',
        on_delete=models.CASCADE,
    )
    alternative_product = models.ForeignKey(
        Product,
        verbose_name=_('alternative moins chère'),
        related_name='generic_for',
        on_delete=models.CASCADE,
    )
    is_verified = models.BooleanField(_('alternative vérifiée par un administrateur'), default=False)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=('source_product', 'alternative_product'),
                name='unique_generic_alternative',
            ),
        ]
        verbose_name = _('alternative générique')
        verbose_name_plural = _('alternatives génériques')

    def __str__(self):
        return f'{self.source_product} → {self.alternative_product}'

    def clean(self):
        super().clean()
        if self.source_product_id and self.source_product_id == self.alternative_product_id:
            raise ValidationError(_('Un produit ne peut pas être sa propre alternative.'))
        if self.source_product_id and self.alternative_product_id:
            if (
                self.source_product.price is None
                or self.alternative_product.price is None
                or self.alternative_product.price >= self.source_product.price
            ):
                raise ValidationError(_('L’alternative doit avoir un prix inférieur au produit de référence.'))


class PrescriptionDocument(models.Model):
    order = models.OneToOneField(
        OrderRequest,
        verbose_name=_('commande'),
        related_name='prescription_document',
        on_delete=models.CASCADE,
    )
    image = models.ImageField(
        _('photo privée de l’ordonnance'),
        storage=private_prescription_storage,
        upload_to=prescription_upload_to,
        validators=[
            FileExtensionValidator(allowed_extensions=PRESCRIPTION_ALLOWED_EXTENSIONS),
            validate_prescription_size,
        ],
    )
    consented_at = models.DateTimeField(_('consentement enregistré le'), auto_now_add=True)
    expires_at = models.DateTimeField(_('suppression prévue le'), default=prescription_expiry)

    class Meta:
        ordering = ['expires_at']
        verbose_name = _('ordonnance privée')
        verbose_name_plural = _('ordonnances privées')

    def __str__(self):
        return f'{self.order.reference} — ordonnance privée'


@receiver(post_delete, sender=PrescriptionDocument)
def delete_prescription_image(sender, instance, **kwargs):
    if instance.image:
        instance.image.delete(save=False)


class PharmacyReview(models.Model):
    pharmacy = models.ForeignKey(
        Pharmacy,
        verbose_name=_('pharmacie'),
        related_name='reviews',
        on_delete=models.CASCADE,
    )
    order = models.OneToOneField(
        OrderRequest,
        verbose_name=_('commande terminée'),
        related_name='review',
        on_delete=models.CASCADE,
    )
    customer = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        verbose_name=_('client'),
        related_name='pharmacy_reviews',
        on_delete=models.CASCADE,
    )
    rating = models.PositiveSmallIntegerField(
        _('note sur 5'),
        choices=[(value, str(value)) for value in range(1, 6)],
    )
    comment = models.CharField(_('commentaire (modéré avant publication)'), max_length=500, blank=True)
    is_approved = models.BooleanField(_('avis approuvé'), default=False)
    created_at = models.DateTimeField(_('date de l’avis'), auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name = _('avis de pharmacie')
        verbose_name_plural = _('avis de pharmacies')

    def __str__(self):
        return f'{self.pharmacy} — {self.rating}/5'

    def clean(self):
        super().clean()
        if self.order_id and self.pharmacy_id and self.order.pharmacy_id != self.pharmacy_id:
            raise ValidationError(_('La commande ne correspond pas à cette pharmacie.'))
        if self.order_id and self.customer_id and self.order.user_id != self.customer_id:
            raise ValidationError(_('Seul le client ayant passé la commande peut laisser un avis.'))
        if self.order_id and self.order.status != OrderRequest.Status.COMPLETED:
            raise ValidationError(_('Un avis est possible uniquement après une commande terminée.'))


class OrderLine(models.Model):
    order = models.ForeignKey(
        OrderRequest,
        verbose_name=_('demande de commande'),
        related_name='lines',
        on_delete=models.CASCADE,
    )
    product = models.ForeignKey(
        Product,
        verbose_name=_('produit'),
        related_name='order_lines',
        blank=True,
        null=True,
        on_delete=models.SET_NULL,
    )
    product_name = models.CharField(_('nom du produit'), max_length=150)
    quantity = models.PositiveIntegerField(_('quantité'))
    unit_price = models.DecimalField(_('prix unitaire (MAD)'), max_digits=8, decimal_places=2)

    class Meta:
        verbose_name = _('ligne de commande')
        verbose_name_plural = _('lignes de commande')

    def __str__(self):
        return f'{self.product_name} × {self.quantity}'

    @property
    def line_total(self):
        return self.unit_price * self.quantity
