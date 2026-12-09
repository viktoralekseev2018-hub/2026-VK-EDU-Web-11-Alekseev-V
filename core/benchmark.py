from django.conf import settings
from django.http import FileResponse, HttpResponse
from django.views.decorators.http import require_GET


@require_GET
def sample(request):
    return FileResponse((settings.STATIC_ROOT / "sample.html").open("rb"), content_type="text/html")


@require_GET
def dynamic(request):
    rows = "".join(f"<li>Вопрос №{i} о работе веб-сервера</li>" for i in range(1, 51))
    return HttpResponse('<!doctype html><html lang="ru"><meta charset="utf-8"><title>AskSpace</title><h1>AskSpace</h1><ol>' + rows + "</ol></html>\n")
