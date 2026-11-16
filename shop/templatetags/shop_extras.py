from django import template

register = template.Library()

@register.filter(name="fcfa")
def fcfa(value):
    """
    Formate un montant entier en FCFA avec espace pour les milliers :
    27000 -> 27 000 FCFA
    """
    if value is None or value == "":
        return "0 FCFA"
    try:
        val = int(round(float(value)))
        formatted = f"{val:,}".replace(",", " ")
        return f"{formatted} FCFA"
    except (ValueError, TypeError):
        return f"{value} FCFA"

@register.filter(name="times")
def times(number):
    try:
        return range(int(number))
    except (ValueError, TypeError):
        return range(0)
