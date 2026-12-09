from time import time

import jwt
from django.conf import settings
from django.http import JsonResponse
from django.views.decorators.cache import never_cache
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_GET, require_http_methods

from core.pagination import paginate
from .tasks import notify_author, publish_answer
from .forms import AnswerForm, AskForm
from .models import Answer, Question, Tag

QUESTIONS_PER_PAGE = 20
ANSWERS_PER_PAGE = 30


def question_list(request, queryset, template, **context):
    query = request.GET.get("q", "").strip()[:100]
    ids = queryset.search(query).values_list("pk", flat=True)
    page = paginate(ids, request, per_page=QUESTIONS_PER_PAGE)
    page.object_list = Question.objects.cards_in_order(page.object_list, request.user)
    return render(request, template, {"page_obj": page, "search_query": query, **context})


@require_GET
def index(request):
    return question_list(request, Question.objects.newest(), "questions/index.html", list_mode="new")


@require_GET
def hot(request):
    return question_list(request, Question.objects.popular(), "questions/hot.html", list_mode="hot")


@require_GET
def tag(request, tag):
    selected = get_object_or_404(Tag, name=tag)
    return question_list(request, Question.objects.by_tag(selected), "questions/tag.html",
                         tag_name=selected.name)


def render_question(request, item, form):
    answers = Answer.objects.for_question(item, request.user)
    page = paginate(answers, request, per_page=ANSWERS_PER_PAGE)
    return render(request, "questions/question.html", {"ws_port": settings.CENTRIFUGO_WS_PORT, "question": item, "page_obj": page, "form": form})


@login_required
def submit_answer(request, question_id):
    item = get_object_or_404(Question.objects.cards(request.user), pk=question_id)
    form = AnswerForm(request.POST)
    if form.is_valid():
        answer = form.save(question=item, author=request.user)
        url = answer.url_on_page(ANSWERS_PER_PAGE)
        transaction.on_commit(lambda: publish_answer.delay(item.pk, answer.pk), robust=True)
        link = request.build_absolute_uri(url)
        transaction.on_commit(lambda: notify_author.delay(answer.pk, link), robust=True)
        return redirect(url)
    return render_question(request, item, form)


@require_http_methods(["GET", "POST"])
def question(request, question_id):
    if request.method == "POST":
        return submit_answer(request, question_id)
    item = get_object_or_404(Question.objects.cards(request.user), pk=question_id)
    return render_question(request, item, AnswerForm())


@login_required
@require_http_methods(["GET", "POST"])
def ask(request):
    form = AskForm(request.POST if request.method == "POST" else None)
    if form.is_valid():
        return redirect(form.save(author=request.user))
    return render(request, "questions/ask.html", {"form": form})


@never_cache
@require_GET
def connection_token(request):
    claims = {"sub": str(request.user.pk or ""), "exp": int(time()) + 600}
    return JsonResponse({"token": jwt.encode(claims, settings.CENTRIFUGO_SECRET, algorithm="HS256")})


@never_cache
@require_GET
def answer_card(request, question_id, answer_id):
    answer = get_object_or_404(Answer.objects.for_question(question_id, request.user)
                               .select_related("question"), pk=answer_id)
    return render(request, "questions/includes/answer_card.html",
                  {"answer": answer, "question": answer.question})


@require_GET
def suggestions(request):
    query = request.GET.get("q", "").strip()[:100]
    items = Question.objects.search(query).newest().only("title")[:7] if query else []
    return JsonResponse({"items": [{"title": q.title, "url": q.get_absolute_url()} for q in items]})
