from django import template
from django.core.cache import cache

register = template.Library()

@register.inclusion_tag('polls/includes/popular_tags.html')
def show_popular_tags():
    tags = cache.get('popular_tags') or []
    return {'tags': tags}

@register.inclusion_tag('polls/includes/best_users.html')
def show_best_users():
    users = cache.get('best_users') or []
    return {'users': users}