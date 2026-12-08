"""
URL configuration for Pharmacie project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/6.1/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.contrib import admin
from django.urls import include, path

from django.conf import settings
from django.conf.urls.static import static

from pharma.views import (
    add_to_cart,
    admin_dashboard,
    assistant_api,
    cart_view,
    catalogue,
    catalogue_offline_data,
    contact,
    home,
    pharmacy_search,
    pharmacist_dashboard,
    offline_page,
    prescription_view,
    register,
    service_worker,
    submit_pharmacy_review,
    services,
    track_order,
    update_cart,
    update_order_status,
    user_dashboard,
    user_login,
    user_logout,
)

urlpatterns = [
    path('i18n/', include('django.conf.urls.i18n')),
    path('admin/', admin.site.urls),
    path('', home, name='home'),
    path('catalogue/', catalogue, name='catalogue'),
    path('catalogue/offline-data/', catalogue_offline_data, name='catalogue_offline_data'),
    path('offline/', offline_page, name='offline_page'),
    path('service-worker.js', service_worker, name='service_worker'),
    path('documents/ordonnance/<int:pk>/', prescription_view, name='prescription_view'),
    path('panier/', cart_view, name='cart'),
    path('panier/ajouter/', add_to_cart, name='add_to_cart'),
    path('panier/modifier/', update_cart, name='update_cart'),
    path('services/', services, name='services'),
    path('contact/', contact, name='contact'),
    path('suivi/', track_order, name='track_order'),
    path('login/', user_login, name='user_login'),
    path('inscription/', register, name='register'),
    path('logout/', user_logout, name='logout'),
    path('dashboard/', user_dashboard, name='user_dashboard'),
    path('dashboard/pharmacien/', pharmacist_dashboard, name='pharmacist_dashboard'),
    path('dashboard/avis/<uuid:reference>/', submit_pharmacy_review, name='submit_pharmacy_review'),
    path('dashboard/admin/', admin_dashboard, name='admin_dashboard'),
    path('dashboard/admin/commande/<uuid:reference>/', update_order_status, name='update_order_status'),
    path('assistant/', assistant_api, name='assistant_api'),
    path('pharmacies/', pharmacy_search, name='pharmacy_search'),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
