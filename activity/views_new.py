import copy

from django.contrib.auth.decorators import login_required
from django.shortcuts import render
from openai import OpenAIError

from .generation_new import answer, new_lesson, save_lesson, visible
from .models import Activity
from .views import get_teacher_group


@login_required
def generate_lesson(request):
    group = get_teacher_group(request, request.GET["group_id"])
    key = f"generated_lesson_{group.id}"  # one chat for each class
    lesson = copy.deepcopy(request.session.get(key)) or new_lesson()  # a copy: the session changes only at the end
    errors, draft = [], ""

    if "restart" in request.POST:
        lesson = new_lesson()
    elif "message" in request.POST:
        try:
            lesson["material"] = request.POST["material"]
            answer(lesson, request.POST["message"])
        except OpenAIError as error:
            errors, draft = [f"Errore del modello, riprova: {error}"], request.POST["message"]
            lesson = {**(request.session.get(key) or new_lesson()), "material": request.POST["material"]}  # forget the unanswered message
    elif "stop" in request.POST:
        errors = save_lesson(lesson, group, request.POST["name"], request.POST["description"])
        if not errors:
            del request.session[key]
            return render(request, "activity/activity.html", {
                "role": "2", "activities": Activity.objects.filter(group_id=group),
                "group_id": group.id, "group_name": group.name,
            })

    request.session[key] = lesson
    return render(request, "activity/generate_lesson_new.html", {
        "group": group, "messages": visible(lesson), "errors": errors, "draft": draft, "material": lesson["material"],
        "phases": [phase["Nome"] for phase in lesson["tables"]["phases"]],
    })
