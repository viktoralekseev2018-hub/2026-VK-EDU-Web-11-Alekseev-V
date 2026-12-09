from django import forms
from django.contrib import admin
from django.db.models import Exists, OuterRef
from django.forms.models import BaseInlineFormSet

from .models import Answer, AnswerLike, Question, QuestionLike, Tag


class AnswerInlineFormSet(BaseInlineFormSet):
    def clean(self):
        super().clean()
        if any(self.errors):
            return

        marked = sum(
            bool(form.cleaned_data.get("is_correct") and not form.cleaned_data.get("DELETE"))
            for form in self.forms
        )
        if self.instance.pk:
            Question.objects.select_for_update().get(pk=self.instance.pk)
            edited_ids = [form.instance.pk for form in self.initial_forms if form.instance.pk]
            marked += self.instance.answers.filter(is_correct=True).exclude(pk__in=edited_ids).count()
        if marked > 1:
            raise forms.ValidationError("Отметьте только один правильный ответ.")

    def save(self, commit=True):
        if commit and self.instance.pk:
            cleared_ids = [
                form.instance.pk for form in self.initial_forms
                if form.cleaned_data.get("DELETE") or not form.cleaned_data.get("is_correct")
            ]
            # Сначала снимаем старую отметку, чтобы сохранить новую при любом порядке строк.
            self.instance.answers.filter(pk__in=cleared_ids, is_correct=True).update(is_correct=False)
        return super().save(commit=commit)


class AnswerInline(admin.TabularInline):
    model = Answer
    formset = AnswerInlineFormSet
    extra = 0

    # Поле ID сохраняет проверку ForeignKey без отдельных запросов за подписями.
    def formfield_for_foreignkey(self, db_field, request, **kwargs):
        if db_field.name == "author":
            kwargs["widget"] = forms.NumberInput
        return super().formfield_for_foreignkey(db_field, request, **kwargs)

    def get_queryset(self, request):
        return super().get_queryset(request).select_related("author")


@admin.register(Question)
class QuestionAdmin(admin.ModelAdmin):
    list_display = ("id", "title", "author", "created_at")
    search_fields = ("title", "author__username")
    list_filter = ("created_at",)
    autocomplete_fields = ("author", "tags")
    list_select_related = ("author",)
    inlines = [AnswerInline]


class AnswerAdminForm(forms.ModelForm):
    class Meta:
        model = Answer
        fields = "__all__"

    def clean(self):
        cleaned = super().clean()
        question = cleaned.get("question")
        if question and cleaned.get("is_correct"):
            Question.objects.select_for_update().get(pk=question.pk)
        return cleaned


@admin.register(Answer)
class AnswerAdmin(admin.ModelAdmin):
    form = AnswerAdminForm
    list_display = ("id", "text_preview", "question", "author", "is_correct")
    search_fields = ("text", "question__title", "author__username")
    list_filter = ("is_correct", "created_at")
    autocomplete_fields = ("question", "author")
    list_select_related = ("question", "author")

    @admin.display(description="Текст")
    def text_preview(self, obj):
        return str(obj)


class TagUsageFilter(admin.SimpleListFilter):
    title = "Использование"
    parameter_name = "used"

    def lookups(self, request, model_admin):
        return (("yes", "Есть вопросы"), ("no", "Без вопросов"))

    def queryset(self, request, queryset):
        used = Exists(Question.tags.through.objects.filter(tag_id=OuterRef("pk")))
        if self.value() == "yes":
            return queryset.filter(used)
        if self.value() == "no":
            return queryset.filter(~used)
        return queryset


@admin.register(Tag)
class TagAdmin(admin.ModelAdmin):
    list_display = ("id", "name")
    search_fields = ("name",)
    list_filter = (TagUsageFilter,)


class LikeAdmin(admin.ModelAdmin):
    list_filter = ("user__is_active",)


@admin.register(QuestionLike)
class QuestionLikeAdmin(LikeAdmin):
    list_display = ("id", "question", "user")
    search_fields = ("question__title", "user__username")
    autocomplete_fields = ("question", "user")
    list_select_related = ("question", "user")


@admin.register(AnswerLike)
class AnswerLikeAdmin(LikeAdmin):
    list_display = ("id", "answer", "user")
    search_fields = ("answer__text", "user__username")
    autocomplete_fields = ("answer", "user")
    list_select_related = ("answer", "user")
