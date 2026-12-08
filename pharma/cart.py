from decimal import Decimal

from django.db.models import F

from .models import Pharmacy, PharmacyInventory, Product

CART_KEY = 'cart'
MAX_QUANTITY = 20


def read_cart(session):
    raw = session.get(CART_KEY, {})
    cleaned = {}
    if not isinstance(raw, dict):
        return cleaned
    for key, value in raw.items():
        try:
            product_id = int(key)
            quantity = int(value)
        except (TypeError, ValueError):
            continue
        if quantity > 0:
            cleaned[str(product_id)] = min(quantity, MAX_QUANTITY)
    return cleaned


def write_cart(session, cart):
    session[CART_KEY] = cart
    session.modified = True


def cart_count(session):
    return sum(read_cart(session).values())


def add_product(session, product, quantity=1):
    apply_pharmacy_stock([product])
    cart = read_cart(session)
    key = str(product.pk)
    current = cart.get(key, 0)
    cart[key] = min(current + max(quantity, 1), product.stock, MAX_QUANTITY)
    write_cart(session, cart)
    return cart[key]


def cart_lines(session):
    cart = read_cart(session)
    if not cart:
        return [], Decimal('0.00')

    products = {
        product.pk: product
        for product in Product.objects.filter(pk__in=[int(pk) for pk in cart], is_active=True)
    }
    apply_pharmacy_stock(list(products.values()))
    lines = []
    total = Decimal('0.00')
    changed = False
    for key, quantity in list(cart.items()):
        product = products.get(int(key))
        if product is None or not product.can_purchase:
            cart.pop(key, None)
            changed = True
            continue
        quantity = min(quantity, product.stock, MAX_QUANTITY)
        if quantity != cart[key]:
            cart[key] = quantity
            changed = True
        line_total = product.price * quantity
        total += line_total
        lines.append({
            'product': product,
            'quantity': quantity,
            'line_total': line_total,
        })
    if changed:
        write_cart(session, cart)
    lines.sort(key=lambda line: line['product'].name)
    return lines, total


def clear_cart(session):
    write_cart(session, {})


class StockError(Exception):
    pass


class PharmacySelectionRequired(Exception):
    pass


def apply_pharmacy_stock(products):
    if not products:
        return
    product_ids = {product.pk for product in products}
    inventory = PharmacyInventory.objects.filter(
        product_id__in=product_ids,
        pharmacy__is_active=True,
        pharmacy__is_verified=True,
    ).values_list('product_id', 'stock', 'is_available')
    tracked_products = set()
    available_by_product = {}
    for product_id, stock, is_available in inventory:
        tracked_products.add(product_id)
        if is_available:
            available_by_product[product_id] = available_by_product.get(product_id, 0) + stock
    for product in products:
        if product.pk in tracked_products:
            product.stock = available_by_product.get(product.pk, 0)


def reserve_stock(lines, pharmacy=None):
    if not lines:
        raise StockError
    for line in lines:
        product = line['product']
        quantity = line['quantity']
        if pharmacy is not None:
            updated = PharmacyInventory.objects.filter(
                pharmacy=pharmacy,
                pharmacy__is_active=True,
                pharmacy__is_verified=True,
                product=product,
                product__is_active=True,
                product__price__isnull=False,
                is_available=True,
                stock__gte=quantity,
            ).update(stock=F('stock') - quantity)
        else:
            has_partner_inventory = PharmacyInventory.objects.filter(
                pharmacy__is_active=True,
                pharmacy__is_verified=True,
                product=product,
            ).exists()
            if has_partner_inventory:
                raise PharmacySelectionRequired
            updated = Product.objects.filter(
                pk=product.pk,
                is_active=True,
                price__isnull=False,
                stock__gte=quantity,
            ).update(stock=F('stock') - quantity)
        if not updated:
            raise StockError
