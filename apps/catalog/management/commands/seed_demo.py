"""Populate a demo catalogue, coupons and a staff user for local exploration.

The catalogue is a modern Kenyan retail assortment (grocery, fashion, home,
electronics) priced in KES, with Swahili display names on products and categories.
The command is idempotent: re-running it updates existing rows instead of
duplicating them.
"""

from __future__ import annotations

from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone
from django.utils.text import slugify

from apps.catalog.models import Category, Inventory, Product, ProductImage, ProductVariant
from apps.promotions.models import Coupon

CATEGORIES = [
    ("Groceries", "Chakula", None),
    ("Maize & Grains", "Nafaka", "Groceries"),
    ("Cooking Oil & Spices", "Mafuta na Viungo", "Groceries"),
    ("Fashion", "Mavazi", None),
    ("Men's Clothing", "Mavazi ya Wanaume", "Fashion"),
    ("Women's Clothing", "Mavazi ya Wanawake", "Fashion"),
    ("Home & Kitchen", "Nyumbani na Jikoni", None),
    ("Electronics", "Umeme", None),
]

# (name, name_sw, category, base_price, description, variants)
# variant: (sku, name, attributes, price_override, weight_grams, stock)
PRODUCTS = [
    (
        "Jogoo Maize Meal",
        "Unga wa Mahindi Jogoo",
        "Maize & Grains",
        "180.00",
        "Fortified maize meal for Ugali, sourced from Kitale.",
        [
            ("UNGA-JOG-2", "2 kg", {"size": "2 kg"}, None, 2000, 150),
            ("UNGA-JOG-5", "5 kg", {"size": "5 kg"}, "420.00", 5000, 50),
        ],
    ),
    (
        "Pishori Aromatic Rice",
        "Mchele wa Pishori",
        "Maize & Grains",
        "280.00",
        "Premium aromatic Pishori rice from Mwea, perfect for Pilau.",
        [("RICE-PISH-2", "2 kg", {"size": "2 kg"}, None, 2000, 200)],
    ),
    (
        "Fresh Fri Cooking Oil",
        "Mafuta ya Kupikia Fresh Fri",
        "Cooking Oil & Spices",
        "650.00",
        "Refined vegetable cooking oil, fortified with Vitamin A.",
        [
            ("OIL-FF-3", "3 litre", {"size": "3 L"}, None, 2800, 100),
            ("OIL-FF-5", "5 litre", {"size": "5 L"}, "1050.00", 4700, 60),
        ],
    ),
    (
        "Ketepa Pride Tea Leaves",
        "Majani ya Chai Ketepa",
        "Cooking Oil & Spices",
        "250.00",
        "Premium Kenyan black tea leaves from the Rift Valley.",
        [("TEA-KET-250", "250 g", {"size": "250 g"}, None, 250, 300)],
    ),
    (
        "Maasai Shuka",
        "Shuka ya Kimaasai",
        "Men's Clothing",
        "1500.00",
        "Authentic cotton Maasai shuka, perfect for cultural events.",
        [
            ("SHUKA-RED-M", "Red / Standard", {"color": "red"}, None, 400, 40),
            ("SHUKA-BLU-M", "Blue / Standard", {"color": "blue"}, None, 400, 35),
        ],
    ),
    (
        "Kitenge Dress",
        "Gauni la Kitenge",
        "Women's Clothing",
        "3500.00",
        "Tailored African Kitenge dress with vibrant patterns.",
        [
            ("KITENGE-GRN", "Green / M", {"color": "green", "size": "M"}, None, 600, 15),
            ("KITENGE-YEL", "Yellow / L", {"color": "yellow", "size": "L"}, "3800.00", 600, 10),
        ],
    ),
    (
        "Ankara Fabric Material",
        "Kitambaa cha Ankara",
        "Women's Clothing",
        "1200.00",
        "High-quality Ankara fabric, 6 yards, perfect for tailoring.",
        [
            ("ANKARA-BLU", "Blue pattern", {"color": "blue"}, None, 800, 30),
            ("ANKARA-ORG", "Orange pattern", {"color": "orange"}, None, 800, 25),
        ],
    ),
    (
        "Hotpoint Gas Cooker",
        "Jiko la Gesi Hotpoint",
        "Home & Kitchen",
        "12500.00",
        "4-burner standing gas cooker with oven and grill.",
        [("KIT-COOK-4B", "4 Burner", {"size": "4 Burner"}, None, 15000, 10)],
    ),
    (
        "Stainless Steel Sufuria",
        "Sufuria ya Chuma",
        "Home & Kitchen",
        "850.00",
        "Heavy-duty 5-litre stainless steel cooking pot.",
        [("KIT-SUF-5L", "5 Litre", {"size": "5L"}, None, 1200, 80)],
    ),
    (
        "Bruhm Ceiling Fan",
        "Feni ya Dari Bruhm",
        "Electronics",
        "4500.00",
        "56-inch ceiling fan with copper winding and 3-year warranty.",
        [("ELEC-FAN-56", "56 inch", {"size": "56 in"}, None, 6500, 25)],
    ),
    (
        "Safaricom Power Bank 10000 mAh",
        "Power Bank ya Safaricom",
        "Electronics",
        "2200.00",
        "Dual-output 10000 mAh power bank with USB-C fast charging.",
        [
            ("ELEC-PB-10K-BLK", "Black", {"color": "black"}, None, 240, 70),
            ("ELEC-PB-10K-WHT", "White", {"color": "white"}, None, 240, 0),
        ],
    ),
    (
        "Oraimo Bluetooth Earbuds",
        "Vifaa vya Masikio vya Bluetooth",
        "Electronics",
        "2800.00",
        "True wireless earbuds with 24-hour battery case.",
        [("ELEC-TWS-01", "Default", {}, None, 120, 50)],
    ),
]

COUPONS = [
    ("JAMBO10", "10% off up to 500 KES", Coupon.Type.PERCENT, "10", "1000", "500", 500, 2),
    (
        "WELCOME150",
        "150 KES off first order over 1500",
        Coupon.Type.FIXED,
        "150",
        "1500",
        None,
        None,
        1,
    ),
    (
        "FREESHIP",
        "Free delivery on orders over 2500 KES",
        Coupon.Type.FREE_SHIPPING,
        "0",
        "2500",
        None,
        None,
        None,
    ),
]


class Command(BaseCommand):
    help = "Seed a demo catalogue, coupons and a staff user (admin / admin12345)."

    @transaction.atomic
    def handle(self, *args, **options):
        categories = self._seed_categories()
        product_count, variant_count = self._seed_products(categories)
        coupon_count = self._seed_coupons()
        self._seed_staff()
        self.stdout.write(
            self.style.SUCCESS(
                f"Seeded {len(categories)} categories, {product_count} products, "
                f"{variant_count} variants, {coupon_count} coupons. Staff login: admin / admin12345"
            )
        )

    def _seed_categories(self) -> dict[str, Category]:
        categories: dict[str, Category] = {}
        for name, name_sw, parent in CATEGORIES:
            cat, _ = Category.objects.update_or_create(
                slug=slugify(name),
                defaults={
                    "name": name,
                    "name_bn": name_sw, # We are using the name_bn field for Swahili names
                    "parent": categories[parent] if parent else None,
                },
            )
            categories[name] = cat
        return categories

    def _seed_products(self, categories: dict[str, Category]) -> tuple[int, int]:
        variant_total = 0
        for name, name_sw, category, price, description, variants in PRODUCTS:
            product, _ = Product.objects.update_or_create(
                slug=slugify(name),
                defaults={
                    "name": name,
                    "name_bn": name_sw,
                    "category": categories[category],
                    "base_price": Decimal(price),
                    "description": description,
                    "is_active": True,
                    "is_featured": True, # Marking all demo products as featured for your new field
                },
            )
            ProductImage.objects.update_or_create(
                product=product,
                sort_order=0,
                defaults={
                    "url": f"https://cdn.example.com/products/{product.slug}.jpg",
                    "alt_text": name,
                },
            )
            for sku, vname, attrs, override, weight, stock in variants:
                variant, _ = ProductVariant.objects.update_or_create(
                    sku=sku,
                    defaults={
                        "product": product,
                        "name": vname,
                        "attributes": attrs,
                        "price": Decimal(override) if override else None,
                        "weight_grams": weight,
                        "is_active": True,
                    },
                )
                inventory, created = Inventory.objects.get_or_create(
                    variant=variant, defaults={"quantity": stock}
                )
                if not created and inventory.quantity < stock:
                    inventory.quantity = stock
                    inventory.save(update_fields=["quantity"])
                variant_total += 1
        return len(PRODUCTS), variant_total

    def _seed_coupons(self) -> int:
        for code, desc, ctype, value, min_amount, max_discount, limit, per_user in COUPONS:
            Coupon.objects.update_or_create(
                code=code,
                defaults={
                    "description": desc,
                    "type": ctype,
                    "value": Decimal(value),
                    "min_order_amount": Decimal(min_amount),
                    "max_discount": Decimal(max_discount) if max_discount else None,
                    "usage_limit": limit,
                    "per_user_limit": per_user,
                    "expires_at": timezone.now() + timezone.timedelta(days=90),
                    "is_active": True,
                },
            )
        return len(COUPONS)

    def _seed_staff(self) -> None:
        User = get_user_model()
        if not User.objects.filter(username="admin").exists():
            User.objects.create_superuser("admin", "admin@example.com", "admin12345")