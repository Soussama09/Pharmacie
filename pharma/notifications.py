import logging

from django.conf import settings
from django.core.mail import send_mail
from django.utils.translation import gettext as _

logger = logging.getLogger(__name__)


def _recipients(order):
    emails = []
    if order.customer_email:
        emails.append(order.customer_email)
    elif order.user_id and order.user.email:
        emails.append(order.user.email)
    admin_email = getattr(settings, 'ADMIN_EMAIL', '')
    if admin_email and admin_email.lower() not in {email.lower() for email in emails}:
        emails.append(admin_email)
    return emails


def _total_label(order):
    if order.total is None:
        return _('À confirmer')
    return f'{order.total:.2f} MAD'


def _payment_label(order):
    if order.payment_method:
        return order.get_payment_method_display()
    return _('Non précisé')


def send_order_notification(order, *, created):
    recipients = _recipients(order)
    if not recipients:
        return

    details = order.medicines or '—'
    if created:
        subject = _('Nouvelle demande PharmaCare %(reference)s') % {'reference': order.reference}
        body = _(
            'Bonjour %(name)s,\n\n'
            'Votre demande %(reference)s a bien été enregistrée.\n\n'
            'Détail :\n%(details)s\n'
            'Total : %(total)s\n'
            'Paiement : %(payment)s\n'
            'Statut : %(status)s\n\n'
            'Conservez cette référence pour le suivi.'
        ) % {
            'name': order.customer_name,
            'reference': order.reference,
            'details': details,
            'total': _total_label(order),
            'payment': _payment_label(order),
            'status': order.get_status_display(),
        }
    else:
        subject = _('Mise à jour PharmaCare %(reference)s') % {'reference': order.reference}
        body = _(
            'Bonjour %(name)s,\n\n'
            'Le statut de votre demande %(reference)s a changé.\n\n'
            'Statut : %(status)s\n'
            'Paiement : %(payment)s (%(payment_status)s)\n'
            'Total : %(total)s'
        ) % {
            'name': order.customer_name,
            'reference': order.reference,
            'status': order.get_status_display(),
            'payment': _payment_label(order),
            'payment_status': order.get_payment_status_display(),
            'total': _total_label(order),
        }

    try:
        send_mail(subject, body, settings.DEFAULT_FROM_EMAIL, recipients, fail_silently=False)
    except Exception:
        logger.exception('Order notification email failed for %s.', order.reference)
