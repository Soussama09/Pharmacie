from django.contrib import admin
from django.utils.html import format_html
from django.urls import reverse

from .models import (
    ContactMessage,
    GenericAlternative,
    OrderLine,
    OrderRequest,
    Pharmacy,
    PharmacyInventory,
    PharmacyMembership,
    PharmacyReview,
    PrescriptionDocument,
    Product,
)
from .notifications import send_order_notification


class OrderLineInline(admin.TabularInline):
    model = OrderLine
    extra = 0
    readonly_fields = ('product', 'product_name', 'quantity', 'unit_price')
    can_delete = False


class PharmacyInventoryInline(admin.TabularInline):
    model = PharmacyInventory
    extra = 0


class PrescriptionDocumentInline(admin.TabularInline):
    model = PrescriptionDocument
    fields = ('private_download', 'consented_at', 'expires_at')
    readonly_fields = ('private_download', 'consented_at', 'expires_at')
    extra = 0
    can_delete = False

    def has_add_permission(self, request, obj=None):
        return False

    @admin.display(description='Ordonnance privée')
    def private_download(self, obj):
        return format_html('<a href="{}">Télécharger le document privé</a>', reverse(
            'prescription_view',
            args=[obj.pk],
        ))


@admin.register(Pharmacy)
class PharmacyAdmin(admin.ModelAdmin):
    list_display = ('name', 'city', 'phone', 'is_verified', 'is_active', 'on_call_start', 'on_call_end')
    list_filter = ('city', 'is_verified', 'is_active')
    search_fields = ('name', 'address', 'city', 'phone')
    list_editable = ('is_verified', 'is_active')
    inlines = (PharmacyInventoryInline,)
    readonly_fields = ('updated_at',)


@admin.register(PharmacyMembership)
class PharmacyMembershipAdmin(admin.ModelAdmin):
    list_display = ('user', 'pharmacy', 'is_approved')
    list_filter = ('is_approved', 'pharmacy__city')
    search_fields = ('user__username', 'user__email', 'pharmacy__name')
    list_editable = ('is_approved',)


@admin.register(GenericAlternative)
class GenericAlternativeAdmin(admin.ModelAdmin):
    list_display = ('source_product', 'alternative_product', 'is_verified')
    list_filter = ('is_verified',)
    list_editable = ('is_verified',)
    search_fields = ('source_product__name', 'alternative_product__name')


@admin.register(PharmacyReview)
class PharmacyReviewAdmin(admin.ModelAdmin):
    list_display = ('pharmacy', 'customer', 'rating', 'is_approved', 'created_at')
    list_filter = ('is_approved', 'rating', 'pharmacy__city')
    list_editable = ('is_approved',)
    search_fields = ('pharmacy__name', 'customer__username', 'comment', 'order__reference')
    readonly_fields = ('order', 'customer', 'pharmacy', 'created_at')


@admin.register(OrderRequest)
class OrderRequestAdmin(admin.ModelAdmin):
    list_display = (
        'reference',
        'customer_name',
        'phone',
        'total',
        'pharmacy_name',
        'pharmacy',
        'created_at',
        'status',
        'payment_status',
    )
    list_filter = ('status', 'payment_status', 'created_at')
    inlines = (OrderLineInline, PrescriptionDocumentInline)
    search_fields = (
        'reference',
        'customer_name',
        'phone',
        'address',
        'medicines',
        'pharmacy_name',
        'pharmacy__name',
        'user__username',
        'user__email',
    )
    list_editable = ('status', 'payment_status')
    readonly_fields = ('created_at',)
    ordering = ('-created_at',)

    def save_model(self, request, obj, form, change):
        previous = None
        if change and obj.pk:
            previous = OrderRequest.objects.filter(pk=obj.pk).values('status', 'payment_status').first()
        super().save_model(request, obj, form, change)
        if not change:
            send_order_notification(obj, created=True)
        elif previous and (
            previous['status'] != obj.status or previous['payment_status'] != obj.payment_status
        ):
            send_order_notification(obj, created=False)


@admin.register(ContactMessage)
class ContactMessageAdmin(admin.ModelAdmin):
    list_display = ('subject', 'name', 'email', 'created_at')
    search_fields = ('subject', 'name', 'email', 'message')
    readonly_fields = ('created_at',)
    ordering = ('-created_at',)


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ('name', 'category', 'price', 'stock', 'is_active', 'updated_at')
    list_filter = ('is_active', 'category')
    list_editable = ('stock', 'is_active',)
    search_fields = (
        'name',
        'name_en',
        'name_ar',
        'category',
        'category_en',
        'category_ar',
        'description',
        'description_en',
        'description_ar',
    )
    fields = (
        'name',
        'name_en',
        'name_ar',
        'category',
        'category_en',
        'category_ar',
        'description',
        'description_en',
        'description_ar',
        'icon',
        'image',
        'photo',
        'price',
        'stock',
        'is_active',
        'created_at',
        'updated_at',
    )
    readonly_fields = ('created_at', 'updated_at')
    ordering = ('category', 'name')
