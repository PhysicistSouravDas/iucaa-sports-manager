from django import template

register = template.Library()

@register.filter
def human_readable(value):
    """
    Converts a filename like Rules_for_unavailable.pdf 
    to 'Rules For Unavailable'
    Also shows CARROM instead of Carrom Rules (and for other sports)
    """
    # Remove .pdf
    if value.lower().endswith('.pdf'):
        value = value[:-4]
    # Replace underscores and hyphens with spaces
    value = value.replace('_', ' ').replace('-', ' ')
    # Capitalize first letter of each word
    value = ' '.join(word.capitalize() for word in value.split())
    if 'unavailable' in value.lower():
        value = "General Rules of Unavailability"
    elif 'badminton' in value.lower():
        value = 'Badminton (PDF)'
    else:
        # dirty implementation of having 2 words in case of table tennis
        # else one word
        value = value.split()[0].upper() if not "table" in value.lower() else f"{value.split()[0].upper()} {value.split()[1].upper()}"
    return value

