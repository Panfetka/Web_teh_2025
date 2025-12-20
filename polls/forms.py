from django import forms
from polls.models import Question, Answer, Tag
from django.db import transaction


class QuestionForm(forms.ModelForm):
    tags_input = forms.CharField(
        max_length=100,
        required=False,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'python, django, web-development'
        }),
        help_text='Enter tags separated by commas'
    )

    class Meta:
        model = Question
        fields = ['title', 'description']
        widgets = {
            'title': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Title of your question'
            }),
            'description': forms.Textarea(attrs={
                'class': 'form-control',
                'placeholder': 'Detailed description of your question',
                'rows': 10
            })
        }
        labels = {
            'description': 'Question Text'
        }

    def clean_tags_input(self):
        tags_str = self.cleaned_data.get('tags_input', '')

        if tags_str:
            tag_names = [tag.strip() for tag in tags_str.split(',') if tag.strip()]

            if len(tag_names) > 5:
                raise forms.ValidationError("Можно указать не более 5 тегов.")

            for tag_name in tag_names:
                if len(tag_name) > 50:
                    raise forms.ValidationError(
                        f"Тег '{tag_name}' слишком длинный. Максимум 50 символов."
                    )
                if len(tag_name) < 2:
                    raise forms.ValidationError(
                        f"Тег '{tag_name}' слишком короткий. Минимум 2 символа."
                    )

                import re
                if not re.match(r'^[a-zA-Z0-9\-_ ]+$', tag_name):
                    raise forms.ValidationError(
                        f"Тег '{tag_name}' содержит недопустимые символы. "
                        "Разрешены только буквы, цифры, пробелы, дефисы и подчеркивания.")
        return tags_str

    def process_tags(self, question, tags_str):
        if not tags_str:
            return

        tag_names = [tag.strip() for tag in tags_str.split(',') if tag.strip()]
        tag_names = list(dict.fromkeys(tag_name.lower() for tag_name in tag_names))  # Уникальные

        tags_to_add = []

        for tag_name in tag_names:
            existing_tag = Tag.objects.filter(name__iexact=tag_name).first()

            if existing_tag:
                tags_to_add.append(existing_tag)
            else:
                tag = Tag.objects.create(name=tag_name, usage_count=0)
                tags_to_add.append(tag)

        question.tags.add(*tags_to_add)

        from django.db.models import F
        Tag.objects.filter(pk__in=[tag.pk for tag in tags_to_add]).update(
            usage_count=F('usage_count') + 1
        )

    def clean_title(self):
        title = self.cleaned_data.get('title')

        if title:
            if len(title) < 10:
                raise forms.ValidationError(
                    "Заголовок слишком короткий. Минимум 10 символов."
                )

            if len(title) > 200:
                raise forms.ValidationError(
                    "Заголовок слишком длинный. Максимум 200 символов."
                )
        return title

    def clean_description(self):
        description = self.cleaned_data.get('description')

        if description:
            if len(description.strip()) < 20:
                raise forms.ValidationError(
                    "Описание вопроса слишком короткое. Минимум 20 символов."
                )

            if len(description) > 5000:
                raise forms.ValidationError(
                    "Описание вопроса слишком длинное. Максимум 5000 символов."
                )

            spam_keywords = ['buy now', 'click here', 'make money fast']
            if any(keyword in description.lower() for keyword in spam_keywords):
                raise forms.ValidationError(
                    "Описание содержит запрещенные слова."
                )
        return description

    @transaction.atomic
    def save(self, commit=True, author=None):
        question = super().save(commit=False)
        if author:
            question.author = author

        if commit:
            try:
                question.save()
                tags_str = self.cleaned_data.get('tags_input', '')
                if tags_str:
                    tag_names = [tag.strip() for tag in tags_str.split(',') if tag.strip()]
                    tag_names = list(dict.fromkeys(tag_name.lower() for tag_name in tag_names))

                    if tag_names:
                        existing_tags = Tag.objects.filter(name__in=tag_names)
                        existing_tag_dict = {tag.name.lower(): tag for tag in existing_tags}
                        tags_to_create = []
                        for tag_name in tag_names:
                            if tag_name not in existing_tag_dict:
                                tags_to_create.append(existing_tag_dict[tag_name])

                        if tags_to_create:
                            created_tags = Tag.objects.bulk_create(tags_to_create)
                            for tag in created_tags:
                                existing_tag_dict[tag.name.lower()] = tag

                        all_tags = [existing_tag_dict[tag_name] for tag_name in tag_names]
                        question.tags.add(*all_tags)
                        tag_ids = [tag.id for tag in all_tags]
                        from django.db.models import F
                        Tag.objects.filter(pk__in=tag_ids).update(usage_count=F('usage_count') + 1)
                question.refresh_from_db()
            except Exception as e:
                import logging
                logger = logging.getLogger(__name__)
                logger.error(f"Error saving question with tags: {e}")
                raise
        return question


class AnswerForm(forms.ModelForm):
    class Meta:
        model = Answer
        fields = ['text']
        widgets = {
            'text': forms.Textarea(attrs={
                'class': 'form-control',
                'placeholder': 'Write your answer here...',
                'rows': 6,
                'maxlength': '10000'
            })
        }
        help_texts = {
            'text': 'Максимум 10000 символов. Минимум 10 символов.'
        }

    def clean_text(self):
        text = self.cleaned_data.get('text')
        if text:
            if len(text.strip()) < 10:
                raise forms.ValidationError(
                    "Ответ слишком короткий. Минимум 10 символов."
                )

            if len(text) > 10000:
                raise forms.ValidationError(
                    "Ответ слишком длинный. Максимум 10000 символов."
                )
        return text

    @transaction.atomic
    def save(self, commit=True, author=None, question=None):
        answer = super().save(commit=False)
        if author:
            answer.author = author
        if question:
            answer.question = question
        if commit:
            try:
                answer.save()
                if question and hasattr(question, 'answer_count'):
                    from django.db.models import F
                    Question.objects.filter(pk=question.pk).update(
                        answer_count=F('answer_count') + 1
                    )
                    question.refresh_from_db()

            except Exception as e:
                import logging
                logger = logging.getLogger(__name__)
                logger.error(f"Error saving answer: {e}")
                raise
            return answer