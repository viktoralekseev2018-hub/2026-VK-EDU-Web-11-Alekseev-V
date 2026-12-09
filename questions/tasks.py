from celery import shared_task
from django.core.cache import cache

from core.context_processors import popular_tags
from .models import Question


@shared_task
def refresh_popular_tags():
    cache.set("popular_tags", popular_tags())


@shared_task
def refresh_best_members():
    cache.set("best_members", Question.objects.top_authors())
