from django.core.cache import cache

from questions.models import Question, Tag


def popular_tags():
    return [{"name": tag.name, "count": tag.count, "url": tag.get_absolute_url()}
            for tag in Tag.objects.popular()]


def sidebar(request):
    return {
        "popular_tags": cache.get_or_set("popular_tags", popular_tags),
        "best_members": cache.get_or_set("best_members", Question.objects.top_authors),
    }
