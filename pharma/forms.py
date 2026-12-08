from django import forms
from django.conf import settings
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User
from django.core.validators import FileExtensionValidator
from django.forms import inlineformset_factory
from django.utils.translation import gettext_lazy as _

from .models import (
    ContactMessage,
    OrderRequest,
    Pharmacy,
    PharmacyInventory,
    PharmacyReview,
    Product,
    PRESCRIPTION_ALLOWED_EXTENSIONS,
    validate_prescription_size,
)
from .phones import normalize_phone


class LoginForm(forms.Form):
    username = forms.CharField(
        label=_('Nom d’utilisateur ou adresse e-mail'),
        max_length=150,
        widget=forms.TextInput(attrs={
            'placeholder': _('Nom d’utilisateur ou adresse e-mail'),
            'autocomplete': 'username',
        }),
    )
    password = forms.CharField(
        label=_('Mot de passe'),
        widget=forms.PasswordInput(attrs={
            'placeholder': _('Mot de passe'),
            'autocomplete': 'current-password',
        }),
    )


class RegistrationForm(UserCreationForm):
    email = forms.EmailField(
        label=_('Adresse e-mail'),
        widget=forms.EmailInput(attrs={
            'placeholder': _('vous@exemple.com'),
            'autocomplete': 'email',
        }),
    )

    class Meta(UserCreationForm.Meta):
        model = User
        fields = ('username', 'email')
        labels = {
            'username': _('Nom d’utilisateur'),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['password1'].label = _('Mot de passe')
        self.fields['password2'].label = _('Confirmer le mot de passe')

    def clean_email(self):
        email = self.cleaned_data['email'].strip().lower()
        if email == settings.ADMIN_EMAIL.lower():
            raise forms.ValidationError(_('Cette adresse e-mail est réservée à l’administrateur.'))
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError(_('Cette adresse e-mail est déjà utilisée.'))
        return email


def _prescription_image_field():
    return forms.ImageField(
        label=_('Photo de l’ordonnance (JPEG, PNG ou WEBP, 8 Mo maximum)'),
        required=False,
        validators=[
            FileExtensionValidator(allowed_extensions=PRESCRIPTION_ALLOWED_EXTENSIONS),
            validate_prescription_size,
        ],
        widget=forms.ClearableFileInput(attrs={'accept': 'image/jpeg,image/png,image/webp'}),
    )


class PrescriptionUploadFieldsMixin:
    def clean(self):
        cleaned_data = super().clean()
        if cleaned_data.get('prescription_image') and not cleaned_data.get('prescription_consent'):
            self.add_error('prescription_consent', _('Votre accord est nécessaire pour envoyer l’ordonnance.'))
        return cleaned_data


class OrderRequestForm(PrescriptionUploadFieldsMixin, forms.ModelForm):
    prescription_image = _prescription_image_field()
    prescription_consent = forms.BooleanField(
        label=_('J’accepte le stockage privé de cette image pendant 30 jours maximum.'),
        required=False,
    )

    class Meta:
        model = OrderRequest
        fields = [
            'customer_name',
            'phone',
            'customer_email',
            'address',
            'medicines',
            'notes',
            'pharmacy_name',
            'pharmacy_address',
            'pharmacy',
        ]
        labels = {
            'customer_name': _('Nom complet'),
            'phone': _('Téléphone'),
            'customer_email': _('Adresse e-mail'),
            'address': _('Adresse'),
            'medicines': _('Votre demande'),
            'notes': _('Informations complémentaires'),
        }
        widgets = {
            'customer_name': forms.TextInput(attrs={
                'placeholder': _('Ex. Sara El Amrani'),
                'autocomplete': 'name',
            }),
            'phone': forms.TextInput(attrs={
                'placeholder': _('06 00 00 00 00'),
                'autocomplete': 'tel',
                'type': 'tel',
            }),
            'customer_email': forms.EmailInput(attrs={
                'placeholder': _('vous@exemple.com'),
                'autocomplete': 'email',
            }),
            'address': forms.TextInput(attrs={
                'placeholder': _('Quartier, rue et ville au Maroc'),
                'autocomplete': 'street-address',
            }),
            'medicines': forms.Textarea(attrs={
                'placeholder': _('Nom du produit et quantité souhaitée'),
                'rows': 3,
            }),
            'notes': forms.Textarea(attrs={
                'placeholder': _('Détails utiles pour préparer votre demande (facultatif)'),
                'rows': 3,
            }),
            'pharmacy_name': forms.HiddenInput(),
            'pharmacy_address': forms.HiddenInput(),
            'pharmacy': forms.HiddenInput(),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['pharmacy'].queryset = Pharmacy.objects.filter(is_active=True, is_verified=True)

    def clean_phone(self):
        return _clean_phone(self.cleaned_data['phone'])


class ContactMessageForm(forms.ModelForm):
    class Meta:
        model = ContactMessage
        fields = ['name', 'email', 'subject', 'message']
        labels = {
            'name': _('Nom complet'),
            'email': _('Adresse e-mail'),
            'subject': _('Sujet'),
            'message': _('Message'),
        }
        widgets = {
            'name': forms.TextInput(attrs={'placeholder': _('Votre nom'), 'autocomplete': 'name'}),
            'email': forms.EmailInput(attrs={'placeholder': _('vous@exemple.com'), 'autocomplete': 'email'}),
            'subject': forms.TextInput(attrs={'placeholder': _('Comment pouvons-nous vous aider ?')}),
            'message': forms.Textarea(attrs={'placeholder': _('Écrivez votre message ici…'), 'rows': 5}),
        }


class TrackingForm(forms.Form):
    reference = forms.UUIDField(
        label=_('Référence de suivi'),
        widget=forms.TextInput(attrs={
            'placeholder': _('Ex. 2f1c…'),
            'autocomplete': 'off',
            'spellcheck': 'false',
        }),
    )
    phone = forms.CharField(
        label=_('Téléphone utilisé pour la demande'),
        max_length=30,
        widget=forms.TextInput(attrs={
            'placeholder': _('06 00 00 00 00'),
            'autocomplete': 'tel',
            'type': 'tel',
        }),
    )

    def clean_phone(self):
        return _clean_phone(self.cleaned_data['phone'])


class CartCheckoutForm(PrescriptionUploadFieldsMixin, forms.Form):
    prescription_image = _prescription_image_field()
    prescription_consent = forms.BooleanField(
        label=_('J’accepte le stockage privé de cette image pendant 30 jours maximum.'),
        required=False,
    )

    customer_name = forms.CharField(
        label=_('Nom complet'),
        max_length=120,
        widget=forms.TextInput(attrs={'placeholder': _('Ex. Sara El Amrani'), 'autocomplete': 'name'}),
    )
    phone = forms.CharField(
        label=_('Téléphone'),
        max_length=30,
        widget=forms.TextInput(attrs={
            'placeholder': _('06 00 00 00 00'),
            'autocomplete': 'tel',
            'type': 'tel',
        }),
    )
    customer_email = forms.EmailField(
        label=_('Adresse e-mail'),
        required=False,
        widget=forms.EmailInput(attrs={'placeholder': _('vous@exemple.com'), 'autocomplete': 'email'}),
    )
    address = forms.CharField(
        label=_('Adresse'),
        max_length=240,
        required=False,
        widget=forms.TextInput(attrs={
            'placeholder': _('Quartier, rue et ville au Maroc'),
            'autocomplete': 'street-address',
        }),
    )
    notes = forms.CharField(
        label=_('Informations complémentaires'),
        required=False,
        max_length=1200,
        widget=forms.Textarea(attrs={'rows': 3}),
    )
    pharmacy = forms.ModelChoiceField(
        label=_('Pharmacie pour le retrait'),
        queryset=Pharmacy.objects.none(),
        required=False,
        empty_label=_('Choisir une pharmacie partenaire'),
    )
    payment_method = forms.ChoiceField(
        label=_('Paiement'),
        choices=OrderRequest.PaymentMethod.choices,
        initial=OrderRequest.PaymentMethod.CASH,
    )

    def clean_phone(self):
        return _clean_phone(self.cleaned_data['phone'])

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['pharmacy'].queryset = Pharmacy.objects.filter(is_active=True, is_verified=True)

    def clean(self):
        cleaned_data = super().clean()
        if not cleaned_data.get('pharmacy') and not cleaned_data.get('address', '').strip():
            self.add_error('address', _('Indiquez une adresse de livraison ou choisissez une pharmacie pour le retrait.'))
        return cleaned_data


class PharmacyProfileForm(forms.ModelForm):
    class Meta:
        model = Pharmacy
        fields = ('phone', 'opening_hours', 'on_call_start', 'on_call_end')
        widgets = {
            'on_call_start': forms.DateTimeInput(
                format='%Y-%m-%dT%H:%M',
                attrs={'type': 'datetime-local'},
            ),
            'on_call_end': forms.DateTimeInput(
                format='%Y-%m-%dT%H:%M',
                attrs={'type': 'datetime-local'},
            ),
        }

    def clean(self):
        cleaned_data = super().clean()
        start = cleaned_data.get('on_call_start')
        end = cleaned_data.get('on_call_end')
        if bool(start) != bool(end):
            raise forms.ValidationError(_('Renseignez le début et la fin de la garde.'))
        if start and end and end <= start:
            raise forms.ValidationError(_('La fin de garde doit être après son début.'))
        return cleaned_data


class PharmacyInventoryForm(forms.ModelForm):
    class Meta:
        model = PharmacyInventory
        fields = ('product', 'stock', 'is_available')
        widgets = {
            'stock': forms.NumberInput(attrs={'min': 0}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['product'].queryset = Product.objects.filter(is_active=True)


class PharmacyReviewForm(forms.ModelForm):
    class Meta:
        model = PharmacyReview
        fields = ('rating', 'comment')
        labels = {
            'rating': _('Votre note'),
            'comment': _('Commentaire (facultatif, modéré avant publication)'),
        }
        widgets = {
            'comment': forms.Textarea(attrs={'rows': 4, 'maxlength': 500}),
        }


PharmacyInventoryFormSet = inlineformset_factory(
    Pharmacy,
    PharmacyInventory,
    form=PharmacyInventoryForm,
    extra=1,
    can_delete=False,
)


def _clean_phone(value):
    phone = normalize_phone(value)
    if not 9 <= len(phone) <= 15:
        raise forms.ValidationError(_('Saisissez un numéro de téléphone valide.'))
    return phone
