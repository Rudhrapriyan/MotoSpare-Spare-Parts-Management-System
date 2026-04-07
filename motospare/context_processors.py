def cart(request):
    """The cart badge in the header, on every page."""
    items = request.session.get("cart", {}).values()
    return {"cart_count": sum(int(item.get("quantity", 0)) for item in items)}
