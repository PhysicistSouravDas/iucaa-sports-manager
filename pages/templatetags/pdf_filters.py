from django import template

register = template.Library()

@register.filter
def human_readable(value):
    """
    Converts a filename like Rules_for_unavailable.pdf 
    to 'Rules For Unavailable'
    """
    # Remove .pdf
    if value.lower().endswith('.pdf'):
        value = value[:-4]
    # Replace underscores and hyphens with spaces
    value = value.replace('_', ' ').replace('-', ' ')
    # Capitalize first letter of each word
    value = ' '.join(word.capitalize() for word in value.split())
    return value

