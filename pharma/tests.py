import json
from pathlib import Path
from tempfile import TemporaryDirectory
from decimal import Decimal
from datetime import timedelta
from io import BytesIO, StringIO
from urllib.error import HTTPError, URLError
from unittest.mock import patch

from PIL import Image
from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.core.management import call_command
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from .models import (
    ContactMessage,
    GenericAlternative,
    OrderRequest,
    Pharmacy,
    PharmacyInventory,
    PharmacyMembership,
    PharmacyReview,
    PrescriptionDocument,
    Product,
)


class OrderRequestTests(TestCase):
    def test_demo_products_command_is_idempotent_and_preserves_existing_data(self):
        initial_count = Product.objects.count()

        call_command('seed_demo_products', stdout=StringIO())
        demo_products = Product.objects.filter(name__endswith='(Démo)')
        self.assertEqual(demo_products.count(), 21)
        self.assertTrue(all(product.can_purchase for product in demo_products))

        product = demo_products.first()
        product.stock = 3
        product.save(update_fields=['stock'])

        call_command('seed_demo_products', stdout=StringIO())

        self.assertEqual(Product.objects.count(), initial_count + 21)
        product.refresh_from_db()
        self.assertEqual(product.stock, 3)

    def test_home_page_displays_order_form_and_map(self):
        response = self.client.get(reverse('home'))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'class="site-header fluid-glass"')
        self.assertContains(response, 'pharma/js/fluid-glass.js')
        self.assertContains(response, 'id="map"')
        self.assertContains(response, 'value="Marrakech"')
        self.assertContains(response, 'id="open-only"')
        self.assertContains(response, 'id="assistant-widget"')
        self.assertContains(response, 'name="customer_name"')
        self.assertContains(response, 'name="medicines"')

    def test_assistant_suggestions_follow_the_selected_language(self):
        english_response = self.client.get(reverse('home'), HTTP_ACCEPT_LANGUAGE='en')
        self.assertContains(
            english_response,
            'data-chat-suggestion="How can I find an open pharmacy?"',
        )
        self.assertContains(english_response, 'Suggested questions')

        arabic_response = self.client.get(reverse('home'), HTTP_ACCEPT_LANGUAGE='ar')
        self.assertContains(
            arabic_response,
            'data-chat-suggestion="كيف أجد صيدلية مفتوحة؟"',
        )
        self.assertContains(arabic_response, 'أسئلة مقترحة')

    def test_valid_order_request_is_saved_and_confirmation_is_shown(self):
        response = self.client.post(reverse('home'), {
            'customer_name': 'Sara El Amrani',
            'phone': '0612345678',
            'address': 'Maarif, Casablanca',
            'medicines': 'Paracétamol, boîte de 16',
            'notes': 'Appeler avant la livraison.',
            'pharmacy_name': 'Pharmacie du Centre',
            'pharmacy_address': 'Maarif, Casablanca',
        }, follow=True)

        self.assertRedirects(response, reverse('home'))
        self.assertEqual(OrderRequest.objects.count(), 1)
        order = OrderRequest.objects.get()
        self.assertEqual(order.customer_name, 'Sara El Amrani')
        self.assertEqual(order.pharmacy_name, 'Pharmacie du Centre')
        self.assertEqual(order.pharmacy_address, 'Maarif, Casablanca')
        self.assertEqual(order.status, OrderRequest.Status.NEW)
        self.assertContains(response, str(order.reference))
        self.assertContains(response, 'Votre demande a bien été envoyée')

    def test_prescription_upload_requires_consent_and_is_private_and_expiring(self):
        User = get_user_model()
        customer = User.objects.create_user(username='ordonnance-client', password='secret123')
        image_buffer = BytesIO()
        Image.new('RGB', (1, 1), color='white').save(image_buffer, format='PNG')
        image_bytes = image_buffer.getvalue()

        with TemporaryDirectory() as private_root, override_settings(PRIVATE_MEDIA_ROOT=private_root):
            self.client.force_login(customer)
            invalid_response = self.client.post(reverse('home'), {
                'customer_name': 'Client ordonnance',
                'phone': '0612345678',
                'address': 'Casablanca',
                'medicines': 'Demande liée à une ordonnance',
                'prescription_image': SimpleUploadedFile('prescription.png', image_bytes, 'image/png'),
            })
            self.assertEqual(invalid_response.status_code, 200)
            self.assertEqual(OrderRequest.objects.count(), 0)
            self.assertContains(invalid_response, 'Votre accord est nécessaire')

            response = self.client.post(reverse('home'), {
                'customer_name': 'Client ordonnance',
                'phone': '0612345678',
                'address': 'Casablanca',
                'medicines': 'Demande liée à une ordonnance',
                'prescription_image': SimpleUploadedFile('prescription.png', image_bytes, 'image/png'),
                'prescription_consent': 'on',
            })
            self.assertRedirects(response, reverse('home'))
            document = PrescriptionDocument.objects.get()
            stored_path = Path(document.image.path)
            self.assertTrue(stored_path.is_file())
            self.assertAlmostEqual(
                (document.expires_at - document.consented_at).total_seconds(),
                timedelta(days=30).total_seconds(),
                delta=2,
            )
            with self.assertRaises(ValueError):
                document.image.url

            download = self.client.get(reverse('prescription_view', args=[document.pk]))
            self.assertEqual(download.status_code, 200)
            self.assertEqual(download['Cache-Control'], 'private, no-store')
            self.assertEqual(download['X-Content-Type-Options'], 'nosniff')
            self.assertIn('attachment', download['Content-Disposition'])
            self.assertEqual(b''.join(download.streaming_content), image_bytes)

            other_customer = User.objects.create_user(username='autre-client', password='secret123')
            self.client.force_login(other_customer)
            self.assertEqual(self.client.get(reverse('prescription_view', args=[document.pk])).status_code, 404)

            self.client.force_login(customer)
            document.expires_at = timezone.now() - timedelta(seconds=1)
            document.save(update_fields=['expires_at'])
            self.assertEqual(self.client.get(reverse('prescription_view', args=[document.pk])).status_code, 404)
            self.assertFalse(PrescriptionDocument.objects.filter(pk=document.pk).exists())
            self.assertFalse(stored_path.exists())

            expired_order = OrderRequest.objects.create(
                user=customer,
                customer_name='Client',
                phone='0612345678',
                address='Casablanca',
                medicines='Demande expirée',
            )
            expired_document = PrescriptionDocument.objects.create(
                order=expired_order,
                image=SimpleUploadedFile('old-prescription.png', image_bytes, 'image/png'),
                expires_at=timezone.now() - timedelta(days=1),
            )
            expired_path = Path(expired_document.image.path)
            call_command('purge_expired_prescriptions', stdout=StringIO())
            self.assertFalse(PrescriptionDocument.objects.filter(pk=expired_document.pk).exists())
            self.assertFalse(expired_path.exists())

    def test_signed_in_order_is_attached_to_account_and_dashboard_is_private(self):
        User = get_user_model()
        customer = User.objects.create_user(username='client', password='secret123')
        other_customer = User.objects.create_user(username='autre', password='secret123')
        own_order = OrderRequest.objects.create(
            user=customer,
            customer_name='Client',
            phone='0612345678',
            address='Casablanca',
            medicines='Commande personnelle',
        )
        OrderRequest.objects.create(
            user=other_customer,
            customer_name='Autre client',
            phone='0698765432',
            address='Rabat',
            medicines='Commande privée',
        )

        self.client.force_login(customer)
        response = self.client.post(reverse('home'), {
            'customer_name': 'Client',
            'phone': '0612345678',
            'address': 'Casablanca',
            'medicines': 'Nouvelle commande',
            'notes': '',
            'pharmacy_name': '',
            'pharmacy_address': '',
        })

        self.assertRedirects(response, reverse('home'))
        self.assertEqual(OrderRequest.objects.get(medicines='Nouvelle commande').user, customer)

        dashboard_response = self.client.get(reverse('user_dashboard'))
        self.assertContains(dashboard_response, own_order.reference)
        self.assertContains(dashboard_response, 'Commande personnelle')
        self.assertNotContains(dashboard_response, 'Commande privée')

    def test_invalid_order_request_is_not_saved(self):
        response = self.client.post(reverse('home'), {
            'customer_name': '',
            'phone': '',
            'address': '',
            'medicines': '',
            'notes': '',
        })

        self.assertEqual(response.status_code, 200)
        self.assertEqual(OrderRequest.objects.count(), 0)
        self.assertContains(response, 'Ce champ est obligatoire')

    def test_order_tracking_requires_reference_and_phone(self):
        order = OrderRequest.objects.create(
            customer_name='Sara El Amrani',
            phone='0612345678',
            address='Maarif, Casablanca',
            medicines='Demande privée',
        )

        response = self.client.post(reverse('track_order'), {
            'reference': str(order.reference),
            'phone': '0612345678',
        })

        self.assertContains(response, 'Votre demande a bien été retrouvée')
        self.assertContains(response, 'Nouvelle')
        self.assertNotContains(response, 'Demande privée')

        wrong_phone_response = self.client.post(reverse('track_order'), {
            'reference': str(order.reference),
            'phone': '0600000000',
        })
        self.assertContains(wrong_phone_response, 'Aucune demande trouvée')
        self.assertNotContains(wrong_phone_response, 'Votre demande a bien été retrouvée')

    def test_assistant_returns_gemini_answer(self):
        cache.clear()
        Product.objects.create(
            name='Produit connu par Gemini',
            name_ar='منتج معروف',
            category='Hygiène',
            description='Article de démonstration.',
            price='19.90',
        )
        gemini_response = BytesIO(json.dumps({
            'candidates': [{'content': {'parts': [{'text': 'Bonjour, comment puis-je aider ?'}]}}],
        }).encode('utf-8'))

        with override_settings(
            GEMINI_API_KEY='test-gemini-key',
            GEMINI_MODEL='gemini-3.5-flash-lite',
        ), patch(
            'pharma.views.urlopen',
            return_value=gemini_response,
        ) as mocked_urlopen:
            response = self.client.post(
                reverse('assistant_api'),
                data=json.dumps({'messages': [{'role': 'user', 'content': 'Où sont les pharmacies ?'}]}),
                content_type='application/json',
                HTTP_ACCEPT_LANGUAGE='ar',
            )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()['answer'], 'Bonjour, comment puis-je aider ?')
        self.assertEqual(mocked_urlopen.call_count, 1)
        outgoing_request = mocked_urlopen.call_args_list[0].args[0]
        self.assertEqual(outgoing_request.headers['X-goog-api-key'], 'test-gemini-key')
        self.assertNotIn('test-gemini-key', outgoing_request.full_url)
        self.assertIn('/models/gemini-3.5-flash-lite:generateContent', outgoing_request.full_url)
        request_body = json.loads(outgoing_request.data)
        catalogue_context = request_body['systemInstruction']['parts'][0]['text']
        self.assertIn('منتج معروف', catalogue_context)
        self.assertIn('الكتالوج النشط', catalogue_context)
        self.assertIn('19.90', catalogue_context)

    def test_catalogue_search_displays_active_products(self):
        Product.objects.create(
            name='Crème solaire test',
            category='Prévention',
            description='Protection solaire.',
            price='55.00',
        )
        Product.objects.create(
            name='Produit masqué',
            category='Autre',
            description='Ne doit pas apparaître.',
            is_active=False,
        )

        response = self.client.get(reverse('catalogue'), {'q': 'solaire'})

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Crème solaire test')
        self.assertContains(response, '55,00 MAD')
        self.assertNotContains(response, 'Produit masqué')

    def test_catalogue_category_filter_and_price_sort(self):
        Product.objects.create(
            name='Crème solaire chère',
            category='Prévention',
            description='Protection solaire.',
            price='55.00',
        )
        Product.objects.create(
            name='Crème solaire abordable',
            category='Prévention',
            description='Protection solaire.',
            price='15.00',
        )
        Product.objects.create(
            name='Crème solaire sans prix',
            category='Prévention',
            description='Prix à confirmer.',
        )

        response = self.client.get(reverse('catalogue'), {
            'category': 'Prévention',
            'sort': 'price_asc',
        })

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Crème solaire chère')
        self.assertContains(response, 'Crème solaire abordable')
        self.assertContains(response, 'Crème solaire sans prix')
        self.assertContains(response, 'value="price_asc" selected')
        content = response.content
        self.assertLess(
            content.index('Crème solaire abordable'.encode()),
            content.index('Crème solaire chère'.encode()),
        )
        self.assertLess(
            content.index('Crème solaire chère'.encode()),
            content.index('Crème solaire sans prix'.encode()),
        )

    def test_seed_catalogue_products_display_local_product_images(self):
        response = self.client.get(reverse('catalogue'))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'pharma/images/products/toothbrush.svg')
        self.assertContains(response, 'pharma/images/products/baby-wipes.svg')
        self.assertContains(response, 'alt="Brosse à dents souple"')

    def test_cart_checkout_creates_order_and_reserves_stock(self):
        product = Product.objects.create(
            name='Crème solaire panier',
            category='Prévention',
            description='Protection solaire.',
            price='19.90',
            stock=5,
        )
        self.client.post(reverse('add_to_cart'), {'product_id': product.pk})

        response = self.client.post(reverse('cart'), {
            'customer_name': 'Sara El Amrani',
            'phone': '0612345678',
            'customer_email': 'sara@example.com',
            'address': 'Maarif, Casablanca',
            'notes': '',
            'pharmacy_name': '',
            'pharmacy_address': '',
            'payment_method': OrderRequest.PaymentMethod.CASH,
        })

        self.assertRedirects(response, reverse('cart'))
        order = OrderRequest.objects.get()
        self.assertEqual(order.total, Decimal('19.90'))
        self.assertEqual(order.payment_method, OrderRequest.PaymentMethod.CASH)
        self.assertEqual(order.lines.get().product, product)
        self.assertEqual(order.lines.get().line_total, Decimal('19.90'))
        product.refresh_from_db()
        self.assertEqual(product.stock, 4)
        self.assertEqual(self.client.session.get('cart'), {})

    def test_click_and_collect_reserves_stock_at_the_selected_verified_pharmacy(self):
        product = Product.objects.create(
            name='Crème solaire retrait',
            category='Prévention',
            description='Protection solaire.',
            price='19.90',
            stock=7,
        )
        pharmacy = Pharmacy.objects.create(
            name='Pharmacie partenaire',
            address='10 rue du Centre',
            city='Marrakech',
            latitude=31.63,
            longitude=-7.98,
            is_verified=True,
        )
        inventory = PharmacyInventory.objects.create(pharmacy=pharmacy, product=product, stock=3)
        self.client.post(reverse('add_to_cart'), {'product_id': product.pk})

        unselected_response = self.client.post(reverse('cart'), {
            'customer_name': 'Sara El Amrani',
            'phone': '0612345678',
            'customer_email': '',
            'address': 'Marrakech',
            'notes': '',
            'pharmacy': '',
            'payment_method': OrderRequest.PaymentMethod.CASH,
        })
        self.assertRedirects(unselected_response, reverse('cart'))
        self.assertFalse(OrderRequest.objects.exists())
        inventory.refresh_from_db()
        self.assertEqual(inventory.stock, 3)

        response = self.client.post(reverse('cart'), {
            'customer_name': 'Sara El Amrani',
            'phone': '0612345678',
            'customer_email': '',
            'address': '',
            'notes': '',
            'pharmacy': pharmacy.pk,
            'payment_method': OrderRequest.PaymentMethod.CASH,
        })

        self.assertRedirects(response, reverse('cart'))
        order = OrderRequest.objects.get()
        self.assertEqual(order.pharmacy, pharmacy)
        self.assertEqual(order.pharmacy_name, pharmacy.name)
        self.assertEqual(order.pharmacy_address, pharmacy.address)
        inventory.refresh_from_db()
        product.refresh_from_db()
        self.assertEqual(inventory.stock, 2)
        self.assertEqual(product.stock, 7)

    def test_catalogue_uses_verified_partner_stock_and_ignores_unverified_stock(self):
        product = Product.objects.create(
            name='Produit stock partenaire',
            category='Soins',
            description='Produit de test.',
            price='10.00',
            stock=9,
        )
        verified = Pharmacy.objects.create(
            name='Pharmacie vérifiée',
            address='Centre',
            city='Rabat',
            latitude=34.02,
            longitude=-6.84,
            is_verified=True,
        )
        unverified = Pharmacy.objects.create(
            name='Pharmacie à vérifier',
            address='Agdal',
            city='Rabat',
            latitude=34.01,
            longitude=-6.85,
        )
        PharmacyInventory.objects.create(pharmacy=verified, product=product, stock=2)
        PharmacyInventory.objects.create(pharmacy=unverified, product=product, stock=8)

        response = self.client.get(reverse('catalogue'), {'q': 'stock partenaire'})

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context['products'][0].stock, 2)

    def test_catalogue_shows_only_verified_lower_cost_generic_alternatives(self):
        source = Product.objects.create(
            name='Médicament de référence',
            category='Soins',
            description='Produit de test.',
            price='40.00',
        )
        cheaper = Product.objects.create(
            name='Alternative moins chère',
            category='Soins',
            description='Produit de test.',
            price='20.00',
        )
        unverified = Product.objects.create(
            name='Alternative non vérifiée',
            category='Soins',
            description='Produit de test.',
            price='10.00',
        )
        GenericAlternative.objects.create(
            source_product=source,
            alternative_product=cheaper,
            is_verified=True,
        )
        GenericAlternative.objects.create(
            source_product=source,
            alternative_product=unverified,
        )

        response = self.client.get(reverse('catalogue'), {'q': 'Médicament de référence'})

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Alternative moins chère')
        self.assertContains(response, 'Ne remplacez pas automatiquement votre produit')
        self.assertNotContains(response, 'Alternative non vérifiée')

    def test_offline_catalogue_page_feed_and_root_scoped_service_worker(self):
        Product.objects.create(
            name='Produit hors ligne',
            category='Soins',
            description='Article visible dans le catalogue public.',
            price='15.00',
            stock=4,
        )

        page = self.client.get(reverse('offline_page'))
        feed = self.client.get(reverse('catalogue_offline_data'))
        worker = self.client.get(reverse('service_worker'))
        feed_products = {product['name']: product for product in feed.json()['products']}

        self.assertEqual(page.status_code, 200)
        self.assertContains(page, 'id="offline-products"')
        self.assertEqual(feed.status_code, 200)
        self.assertEqual(feed_products['Produit hors ligne']['stock'], 4)
        self.assertEqual(feed['Cache-Control'], 'no-store')
        self.assertEqual(worker.status_code, 200)
        self.assertEqual(worker['Service-Worker-Allowed'], '/')
        self.assertContains(worker, 'pharmacare-offline-data-v1')

    def test_pharmacist_workspace_requires_approval_and_can_update_inventory(self):
        User = get_user_model()
        pharmacist = User.objects.create_user(username='pharmacien', password='secret123')
        pharmacy = Pharmacy.objects.create(
            name='Pharmacie du quartier',
            address='Rue 1',
            city='Casablanca',
            latitude=33.57,
            longitude=-7.59,
            is_verified=True,
        )
        membership = PharmacyMembership.objects.create(user=pharmacist, pharmacy=pharmacy)
        self.client.force_login(pharmacist)

        denied_response = self.client.get(reverse('pharmacist_dashboard'))
        self.assertRedirects(denied_response, reverse('user_dashboard'))

        membership.is_approved = True
        membership.save(update_fields=['is_approved'])
        self.assertEqual(self.client.get(reverse('pharmacist_dashboard')).status_code, 200)
        product = Product.objects.create(
            name='Produit à gérer',
            category='Soins',
            description='Produit de test.',
            price='12.00',
        )

        response = self.client.post(reverse('pharmacist_dashboard'), {
            'phone': '0522000000',
            'opening_hours': 'Mo-Sa 09:00-18:00',
            'on_call_start': '',
            'on_call_end': '',
            'inventory-TOTAL_FORMS': '1',
            'inventory-INITIAL_FORMS': '0',
            'inventory-MIN_NUM_FORMS': '0',
            'inventory-MAX_NUM_FORMS': '1000',
            'inventory-0-product': str(product.pk),
            'inventory-0-stock': '6',
            'inventory-0-is_available': 'on',
        })

        self.assertRedirects(response, reverse('pharmacist_dashboard'))
        inventory = PharmacyInventory.objects.get(pharmacy=pharmacy, product=product)
        self.assertEqual(inventory.stock, 6)
        pharmacy.refresh_from_db()
        self.assertEqual(pharmacy.opening_hours, 'Mo-Sa 09:00-18:00')

    def test_only_order_owner_can_review_completed_pharmacy_and_only_approved_rating_is_public(self):
        User = get_user_model()
        customer = User.objects.create_user(username='avis-client', password='secret123')
        pharmacy = Pharmacy.objects.create(
            name='Pharmacie notée',
            address='Centre',
            city='Marrakech',
            latitude=31.63,
            longitude=-7.98,
            is_verified=True,
        )
        order = OrderRequest.objects.create(
            user=customer,
            customer_name='Client',
            phone='0612345678',
            address='Marrakech',
            medicines='Commande terminée',
            pharmacy=pharmacy,
            status=OrderRequest.Status.COMPLETED,
        )
        review_url = reverse('submit_pharmacy_review', args=[order.reference])
        self.client.force_login(customer)
        response = self.client.post(review_url, {'rating': '5', 'comment': 'Service rapide.'})

        self.assertRedirects(response, reverse('user_dashboard'))
        review = PharmacyReview.objects.get(order=order)
        self.assertFalse(review.is_approved)

        cache.clear()
        with patch('pharma.views.urlopen', side_effect=URLError('offline')):
            unpublished = self.client.get(reverse('pharmacy_search'), {'lat': '31.6295', 'lon': '-7.9811'})
        self.assertEqual(unpublished.json()['elements'][0]['tags']['pharmacare_review_count'], '0')

        review.is_approved = True
        review.save(update_fields=['is_approved'])
        cache.clear()
        with patch('pharma.views.urlopen', side_effect=URLError('offline')):
            published = self.client.get(reverse('pharmacy_search'), {'lat': '31.6295', 'lon': '-7.9811'})
        self.assertEqual(published.json()['elements'][0]['tags']['pharmacare_rating'], '5.0')
        self.assertEqual(published.json()['elements'][0]['tags']['pharmacare_review_count'], '1')

        other_customer = User.objects.create_user(username='avis-autre', password='secret123')
        self.client.force_login(other_customer)
        self.assertEqual(self.client.get(review_url).status_code, 404)

    def test_language_switcher_selects_english_and_translates_homepage(self):
        response = self.client.post(reverse('set_language'), {
            'language': 'en',
            'next': reverse('home'),
        })

        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.cookies['django_language'].value, 'en')
        english_home = self.client.get(reverse('home'))
        self.assertContains(english_home, 'YOUR HEALTH, CLOSE BY')
        self.assertContains(english_home, 'Find a pharmacy')

    def test_arabic_language_translates_homepage_and_sets_rtl(self):
        response = self.client.post(reverse('set_language'), {
            'language': 'ar',
            'next': reverse('home'),
        })

        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.cookies['django_language'].value, 'ar')
        arabic_home = self.client.get(reverse('home'))
        self.assertContains(arabic_home, '<html lang="ar" dir="rtl">')
        self.assertContains(arabic_home, 'ابحث عن صيدلية')
        self.assertContains(arabic_home, 'الصيدليات')

    def test_arabic_catalogue_uses_arabic_product_content(self):
        Product.objects.create(
            name='Produit de test arabe',
            name_ar='منتج تجريبي',
            category='Hygiène',
            category_ar='النظافة',
            description='Article de démonstration.',
            description_ar='وصف تجريبي للمنتج.',
        )

        response = self.client.get(reverse('catalogue'), HTTP_ACCEPT_LANGUAGE='ar')

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'منتج تجريبي')
        self.assertContains(response, 'النظافة')
        self.assertContains(response, 'وصف تجريبي للمنتج.')

    def test_english_catalogue_uses_translated_product_content_and_mad(self):
        Product.objects.create(
            name='Brosse de test',
            name_en='Test toothbrush',
            category='Hygiène',
            category_en='Hygiene',
            description='Article de démonstration.',
            description_en='A daily oral-care essential.',
            price='19.90',
        )

        response = self.client.get(
            reverse('catalogue'),
            {'q': 'oral-care'},
            HTTP_ACCEPT_LANGUAGE='en',
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Test toothbrush')
        self.assertContains(response, 'Hygiene')
        self.assertContains(response, 'A daily oral-care essential.')
        self.assertContains(response, '19.90 MAD')

    def test_pharmacy_search_returns_openstreetmap_results_for_marrakech(self):
        cache.clear()
        osm_data = {
            'elements': [{
                'type': 'node',
                'lat': 31.63,
                'lon': -7.98,
                'tags': {'amenity': 'pharmacy', 'name': 'Pharmacie Marrakech'},
            }],
        }

        def provider_response(request, timeout):
            if 'photon.komoot.io' in request.full_url:
                return BytesIO(b'{"features":[]}')
            return BytesIO(json.dumps(osm_data).encode())

        with patch('pharma.views.urlopen', side_effect=provider_response) as mocked_urlopen:
            response = self.client.get(reverse('pharmacy_search'), {
                'lat': '31.6295',
                'lon': '-7.9811',
            })

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), osm_data)
        self.assertEqual(mocked_urlopen.call_count, 2)
        outgoing_request = mocked_urlopen.call_args_list[1].args[0]
        self.assertIn(b'31.62950', outgoing_request.data)
        self.assertIn(b'-7.98110', outgoing_request.data)
        self.assertEqual(outgoing_request.headers['User-agent'], 'PharmaCare/1.0 (pharmacy map)')

    def test_pharmacy_search_uses_photon_pharmacy_results(self):
        cache.clear()
        photon_data = {
            'features': [{
                'geometry': {'coordinates': [-8.0985, 31.7678]},
                'properties': {
                    'osm_id': 123,
                    'osm_key': 'amenity',
                    'osm_value': 'pharmacy',
                    'name': 'Pharmacie de secours',
                    'city': 'Tamansourt',
                    'phone': '+212 5 24 00 00 00',
                },
            }],
        }

        def provider_response(request, timeout):
            if 'photon.komoot.io' in request.full_url:
                return BytesIO(json.dumps(photon_data).encode())
            raise HTTPError(request.full_url, 502, 'Bad Gateway', None, BytesIO())

        with patch('pharma.views.urlopen', side_effect=provider_response) as mocked_urlopen:
            response = self.client.get(reverse('pharmacy_search'), {
                'lat': '31.6295',
                'lon': '-7.9811',
            })

        self.assertEqual(response.status_code, 200)
        self.assertEqual(mocked_urlopen.call_count, 1)
        pharmacy = response.json()['elements'][0]
        self.assertEqual(pharmacy['tags']['name'], 'Pharmacie de secours')
        self.assertEqual(pharmacy['tags']['addr:city'], 'Tamansourt')
        self.assertEqual(pharmacy['lat'], 31.7678)
        self.assertEqual(pharmacy['lon'], -8.0985)

    def test_pharmacy_search_rejects_coordinates_outside_morocco(self):
        with patch('pharma.views.urlopen') as mocked_urlopen:
            response = self.client.get(reverse('pharmacy_search'), {'lat': '0', 'lon': '0'})

        self.assertEqual(response.status_code, 400)
        mocked_urlopen.assert_not_called()

    def test_pharmacy_search_returns_only_verified_on_call_partners_when_map_services_fail(self):
        cache.clear()
        now = timezone.now()
        verified = Pharmacy.objects.create(
            name='Pharmacie de garde vérifiée',
            address='Centre',
            city='Marrakech',
            latitude=31.63,
            longitude=-7.98,
            on_call_start=now - timedelta(hours=1),
            on_call_end=now + timedelta(hours=5),
            is_verified=True,
        )
        Pharmacy.objects.create(
            name='Pharmacie non vérifiée',
            address='Centre',
            city='Marrakech',
            latitude=31.631,
            longitude=-7.981,
            on_call_start=now - timedelta(hours=1),
            on_call_end=now + timedelta(hours=5),
        )

        with patch('pharma.views.urlopen', side_effect=URLError('offline')):
            response = self.client.get(reverse('pharmacy_search'), {
                'lat': '31.6295',
                'lon': '-7.9811',
            })

        self.assertEqual(response.status_code, 200)
        elements = response.json()['elements']
        self.assertEqual(len(elements), 1)
        self.assertEqual(elements[0]['tags']['name'], verified.name)
        self.assertEqual(elements[0]['tags']['pharmacare_on_call'], 'yes')
        self.assertEqual(elements[0]['tags']['pharmacare_id'], str(verified.pk))

    @override_settings(GEMINI_API_KEY='')
    def test_assistant_reports_missing_api_key(self):
        response = self.client.post(
            reverse('assistant_api'),
            data=json.dumps({'messages': [{'role': 'user', 'content': 'Bonjour'}]}),
            content_type='application/json',
        )

        self.assertEqual(response.status_code, 503)
        self.assertIn('GEMINI_API_KEY', response.json()['error'])

    def test_contact_message_is_saved(self):
        response = self.client.post(reverse('contact'), {
            'name': 'Sara El Amrani',
            'email': 'sara@example.com',
            'subject': 'Question sur le site',
            'message': 'Comment fonctionne le suivi ?',
        }, follow=True)

        self.assertRedirects(response, reverse('contact'))
        self.assertEqual(ContactMessage.objects.count(), 1)
        self.assertContains(response, 'Votre message a bien été envoyé')

    def test_additional_pages_are_available(self):
        for page in ('catalogue', 'offline_page', 'services', 'contact', 'track_order'):
            with self.subTest(page=page):
                response = self.client.get(reverse(page))
                self.assertEqual(response.status_code, 200)

    def test_login_pages_are_available(self):
        response = self.client.get(reverse('user_login'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'name="username"')
        self.assertContains(response, 'name="password"')
        self.assertContains(response, 'adresse e-mail')

    def test_registration_creates_client_account(self):
        response = self.client.post(reverse('register'), {
            'username': 'nouveauclient',
            'email': 'client@example.com',
            'password1': 'Client-2026!',
            'password2': 'Client-2026!',
        })

        self.assertRedirects(response, reverse('user_dashboard'))
        user = get_user_model().objects.get(username='nouveauclient')
        self.assertEqual(user.email, 'client@example.com')
        self.assertFalse(user.is_staff)

    def test_registration_rejects_admin_email(self):
        response = self.client.post(reverse('register'), {
            'username': 'autre',
            'email': 'oussamasabih11@gmail.com',
            'password1': 'Client-2026!',
            'password2': 'Client-2026!',
        })

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'réservée à l’administrateur')

    def test_user_and_admin_can_login(self):
        User = get_user_model()
        user = User.objects.create_user(username='client', password='secret123')
        admin = User.objects.create_user(
            username='admin',
            email='oussamasabih11@gmail.com',
            password='secret123',
            is_staff=True,
        )

        response = self.client.post(reverse('user_login'), {'username': 'client', 'password': 'secret123'})
        self.assertRedirects(response, reverse('user_dashboard'))

        self.client.logout()
        response = self.client.post(
            reverse('user_login'),
            {'username': 'oussamasabih11@gmail.com', 'password': 'secret123'},
        )
        self.assertRedirects(response, reverse('admin_dashboard'))

    def test_django_admin_accepts_admin_email(self):
        User = get_user_model()
        User.objects.create_user(
            username='admin',
            email='oussamasabih11@gmail.com',
            password='secret123',
            is_staff=True,
            is_superuser=True,
        )

        response = self.client.post('/admin/login/', {
            'username': 'oussamasabih11@gmail.com',
            'password': 'secret123',
            'next': '/admin/',
        })

        self.assertRedirects(response, '/admin/')

    def test_admin_dashboard_has_product_management_links(self):
        admin = get_user_model().objects.create_superuser(
            username='catalogue-admin',
            email='catalogue-admin@example.com',
            password='Admin-2026!',
        )
        product = Product.objects.create(
            name='Produit administrable',
            category='Hygiène',
            description='Article de démonstration.',
        )
        self.client.force_login(admin)

        response = self.client.get(reverse('admin_dashboard'))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context['product_count'], Product.objects.count())
        self.assertContains(response, 'Catalogue produits')
        self.assertContains(response, 'Produit administrable')
        self.assertContains(response, 'Ajouter un produit')
        self.assertContains(response, reverse('admin:pharma_product_add'))
        self.assertContains(response, reverse('admin:pharma_product_changelist'))
        self.assertContains(response, reverse('admin:pharma_product_change', args=[product.pk]))

        english_response = self.client.get(reverse('admin_dashboard'), HTTP_ACCEPT_LANGUAGE='en')
        self.assertContains(english_response, 'Product catalogue')
        self.assertContains(english_response, 'Add a product')
