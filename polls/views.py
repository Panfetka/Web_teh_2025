from .models import Question, Answer, Tag
from django.shortcuts import render, get_object_or_404, redirect
from django.core.paginator import Paginator, PageNotAnInteger, EmptyPage
from django.db.models import Count, Prefetch
from django.contrib.auth import get_user_model
from django.urls import reverse
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from polls.forms import QuestionForm, AnswerForm
from django.urls import reverse_lazy
from django.db import transaction

def paginate(objects_list, request, per_page=10):
    paginator = Paginator(objects_list, per_page)
    page = request.GET.get('page', 1)
    try:
        objects_page = paginator.page(page)
    except PageNotAnInteger:
        objects_page = paginator.page(1)
    except EmptyPage:
        objects_page = paginator.page(paginator.num_pages)

    return objects_page


@login_required(login_url=reverse_lazy('accounts:login'))
@transaction.atomic
def ask_view(request):
    if request.method == "POST":
        form = QuestionForm(request.POST)

        if form.is_valid():
            try:
                question = form.save(commit=True, author=request.user)
                messages.success(request, 'Вопрос успешно добавлен!')
                return redirect('question_detail', question_id=question.id)

            except Exception as e:
                import logging
                logger = logging.getLogger(__name__)
                logger.error(f"Error saving question: {e}")

                messages.error(
                    request,
                    'Произошла ошибка при сохранении вопроса. Попробуйте еще раз.')
        else:
            messages.error(
                request,
                'Пожалуйста, исправьте ошибки в форме.')

        sidebar_data = get_sidebar_data()
        context = {
            'form': form,
            **sidebar_data}
        return render(request, "public/ask.html", context)
    else:
        form = QuestionForm()

    sidebar_data = get_sidebar_data()
    context = {
        'form': form,
        **sidebar_data
    }
    return render(request, "public/ask.html", context)

def get_sidebar_data():
    popular_tags = Tag.objects.annotate(
        question_count=Count('questions')
    ).order_by('-question_count')[:10]

    User = get_user_model()
    best_members = User.objects.annotate(
        question_count=Count('questions'),
        answer_count=Count('answers')
    ).order_by('-question_count', '-answer_count')[:5]

    return {
        'popular_tags': popular_tags,
        'best_members': best_members,
    }

def index_view(request):
     questions = Question.objects.new_questions()
     page_obj = paginate(questions, request, 10)
     sidebar_data = get_sidebar_data()
     context = {
         "page_obj": page_obj,
         "section": "new",
         **sidebar_data
     }
     return render(request, "public/index.html", context)

# def new_questions(self):
#     return self.get_queryset().select_related('author', 'author_profile').prefetch_related('tags').order_by('-likes_count', '-created_at')

# def hot_questions(self):
#     return self.get_queryset().select_related('author', 'author__profile') \
#             .prefetch_related('tags').order_by('-likes_count', '-created_at')

# def by_tag(self, tag_name):
#     return self.get_queryset().select_related('author', 'author__profile') \
#             .prefetch_related('tags').filter(tags__name=tag_name) \
#             .order_by('-created_at')

def hot_questions_view(request):
    questions = Question.objects.hot_questions()
    page_obj = paginate(questions, request, 10)
    sidebar_data = get_sidebar_data()
    context = {
        "page_obj": page_obj,
        "section": "hot",
        **sidebar_data
    }
    return render(request, "public/hot_questions.html", context)

def tag_questions(request, tag_name):
    tag_obj = get_object_or_404(Tag, name=tag_name)

    questions = tag_obj.questions.all().select_related('author__profile')\
    .prefetch_related('tags').order_by('-created_at')
    page_obj = paginate(questions, request, 10)
    sidebar_data = get_sidebar_data()
    return render(request, "public/tag_questions.html", {
      "page_obj": page_obj,
      "tag": tag_name,
      "tag_obj": tag_obj,
      **sidebar_data
      })


def question_view(request, question_id):
    question = get_object_or_404(Question.objects.select_related('author__profile').prefetch_related('tags').prefetch_related(
            Prefetch(
                'answers',
                queryset=Answer.objects
                    .select_related('author__profile')
                    .order_by('-is_accepted', '-is_correct', '-likes_count')
            )
        ),
        id=question_id
    )

    answers = question.answers.all()
    answers_page = paginate(answers, request, 10)
    sidebar_data = get_sidebar_data()

    answer_form = None
    if 'answer_form_data' in request.session:
        answer_form = AnswerForm(request.session['answer_form_data'])
        if 'answer_form_errors' in request.session:
            answer_form._errors = request.session['answer_form_errors']

        del request.session['answer_form_data']
        if 'answer_form_errors' in request.session:
            del request.session['answer_form_errors']
    else:
        answer_form = AnswerForm()

    return render(request, "public/question.html", {
        "question": question,
        "answers": answers_page,
        "page_obj": answers_page,
        "answer_form": answer_form,
        **sidebar_data
    })


@login_required
@transaction.atomic
def add_answer_view(request, question_id):
    question = get_object_or_404(
        Question.objects.select_related('author__profile'),
        id=question_id
    )

    if request.method == 'POST':
        form = AnswerForm(request.POST)

        if form.is_valid():
            try:
                answer = form.save(author=request.user, question=question, commit=True)

                redirect_url = f"{reverse('question_detail', args=[question.id])}#answer-{answer.id}"
                messages.success(request, 'Ответ успешно добавлен!')
                return redirect(redirect_url)

            except Exception as e:
                import logging
                logger = logging.getLogger(__name__)
                logger.error(f"Error saving answer: {e}")

                messages.error(
                    request,
                    'Произошла ошибка при сохранении ответа. Попробуйте еще раз.'
                )
        else:
            request.session['answer_form_data'] = request.POST.dict()
            request.session['answer_form_errors'] = form.errors.get_json_data()
            messages.error(
                request,
                'Пожалуйста, исправьте ошибки в форме ответа.'
            )

    return redirect(reverse('question_detail', args=[question.id]))

