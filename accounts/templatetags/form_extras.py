from django import template

register = template.Library()

@register.filter
def add_class(field, css_class):
    """
    Add CSS classes to a form field widget
    """
    return field.as_widget(attrs={"class": css_class})

@register.filter
def get_item(dictionary, key):
    """
    Get an item from a dictionary using a key
    """
    return dictionary.get(key)