from django.db import migrations, models
from django.db.models import Exists, OuterRef, Q


def keep_first_correct_answer(apps, schema_editor):
    Answer = apps.get_model("questions", "Answer")
    marked = Answer.objects.using(schema_editor.connection.alias).filter(is_correct=True)
    earlier = marked.filter(question_id=OuterRef("question_id"), pk__lt=OuterRef("pk"))
    marked.filter(Exists(earlier)).update(is_correct=False)


class Migration(migrations.Migration):
    dependencies = [
        ("questions", "0002_answerlike_value_questionlike_value_and_more"),
    ]

    operations = [
        migrations.RunPython(keep_first_correct_answer, migrations.RunPython.noop),
        migrations.AddConstraint(
            model_name="answer",
            constraint=models.UniqueConstraint(
                fields=["question"],
                condition=Q(is_correct=True),
                name="one_correct_answer_per_question",
                violation_error_message="У вопроса уже есть правильный ответ.",
            ),
        ),
    ]
