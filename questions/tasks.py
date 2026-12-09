import requests
from django.conf import settings
from celery import shared_task
from django.core.cache import cache
from django.core.mail import send_mail

from core.context_processors import popular_tags
from .models import Answer, Question


@shared_task
def refresh_popular_tags():
    cache.set("popular_tags", popular_tags())


@shared_task
def refresh_best_members():
    cache.set("best_members", Question.objects.top_authors())


@shared_task(autoretry_for=(OSError,), retry_backoff=True, max_retries=4)
def notify_author(answer_id, link):
    answer = Answer.objects.select_related("question__author", "author").filter(pk=answer_id).first()
    if answer and answer.question.author.email:
        send_mail(
            "Новый ответ на ваш вопрос в AskSpace",
            f"{answer.question.title}\n\n{answer.author.username}: {answer.text}\n\n{link}",
            None, [answer.question.author.email],
        )


@shared_task(autoretry_for=(requests.RequestException,), retry_backoff=True, max_retries=4)
def publish_answer(question_id, answer_id):
    response = requests.post(
        settings.CENTRIFUGO_API_URL,
        headers={"X-API-Key": settings.CENTRIFUGO_API_KEY},
        json={"channel": f"question:{question_id}", "data": {"id": answer_id}},
        timeout=5,
    )
    response.raise_for_status()
    if "error" in response.json():
        raise requests.RequestException(str(response.json()["error"]))
