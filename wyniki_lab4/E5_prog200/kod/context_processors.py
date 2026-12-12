from decimal import Decimal

FREE_SHIPPING_THRESHOLD = Decimal("200.00")


def delivery_progress(request):
    basket = getattr(request, "basket", None)
    total = Decimal("0.00")
    if basket is not None:
        total = basket.total_incl_tax or Decimal("0.00")
    remaining = max(
        FREE_SHIPPING_THRESHOLD - total, Decimal("0.00")
    )

    return {
        "free_shipping_remaining": remaining,
        "free_shipping_achieved": total >= FREE_SHIPPING_THRESHOLD,
        "free_shipping_threshold": FREE_SHIPPING_THRESHOLD,
    }
