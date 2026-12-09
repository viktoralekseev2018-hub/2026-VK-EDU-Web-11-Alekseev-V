from functools import wraps

from django.db import transaction
from django.http import JsonResponse
from django.shortcuts import resolve_url

from .forms import CorrectAnswerForm, VoteForm
from .models import Answer, AnswerLike, Question, QuestionLike


def json_post(view):
    @wraps(view)
    def wrapped(request, *args, **kwargs):
        if request.method != "POST":
            return JsonResponse({"error": "Используйте POST."}, status=405, headers={"Allow": "POST"})
        if not request.user.is_authenticated:
            return JsonResponse({"error": "Войдите, чтобы выполнить это действие.",
                                 "login_url": resolve_url("core:login")}, status=401)
        return view(request, *args, **kwargs)
    return wrapped


def invalid_form(form):
    errors = form.errors.get_json_data()
    common = errors.get("__all__", [])
    if common:
        error = common[0]
        status = {"forbidden": 403, "not_found": 404}.get(error["code"], 400)
        return JsonResponse({"error": error["message"], "fields": errors}, status=status)
    return JsonResponse({"error": "Проверьте параметры запроса.", "fields": errors}, status=400)


def change_vote(request, target_id, model, vote_model, relation):
    form = VoteForm(request.POST)
    if not form.is_valid():
        return invalid_form(form)
    result = form.save(user=request.user, target_id=target_id, model=model, vote_model=vote_model, relation=relation)
    if result is None:
        return JsonResponse({"error": "Публикация не найдена."}, status=404)
    return JsonResponse(result)


@json_post
def question_vote(request, question_id):
    return change_vote(request, question_id, Question, QuestionLike, "question")


@json_post
def answer_vote(request, answer_id):
    return change_vote(request, answer_id, Answer, AnswerLike, "answer")


@json_post
@transaction.atomic
def correct_answer(request):
    form = CorrectAnswerForm(request.POST, user=request.user)
    if not form.is_valid():
        return invalid_form(form)
    return JsonResponse(form.save())
