from .models import Question, Answer, Tag, Like
from django.shortcuts import render, get_object_or_404, redirect
from django.core.paginator import Paginator, PageNotAnInteger, EmptyPage
from django.http import JsonResponse
from django.db.models import Count, Prefetch
from django.contrib.auth import get_user_model
from django.urls import reverse
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from polls.forms import QuestionForm, AnswerForm
from django.urls import reverse_lazy
from django.db import transaction
from django.views.decorators.http import require_POST
from django.views.decorators.csrf import csrf_exempt
import json
from realtime.utils import publish_to_channel, generate_centrifuge_token
from django.core.cache import cache
from django.http import JsonResponse
from django.db.models import Q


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
    # popular_tags = Tag.objects.annotate(
    #     question_count=Count('questions')
    # ).order_by('-question_count')[:10]
    popular_tags = cache.get('popular_tags')
    if not popular_tags:
        popular_tags = []

    User = get_user_model()
    # best_members = User.objects.annotate(
    #     question_count=Count('questions'),
    #     answer_count=Count('answers')
    # ).order_by('-question_count', '-answer_count')[:5]
    best_members = cache.get('best_users')
    if not best_members:
        best_members = []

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
        Question.objects.selec1t_related('author__profile'),
        id=question_id
    )

    if request.method == 'POST':
        form = AnswerForm(request.POST)

        if form.is_valid():
            try:
                answer = form.save(author=request.user, question=question, commit=True)
                answer_data = {
                    'id': answer.id,
                    'text': answer.text,
                    'author': {
                        'id': answer.author.id,
                        'username': answer.author.username,
                        'avatar_url': answer.author.profile.avatar.url if hasattr(answer.author, 'profile') else ''
                    },
                    'created_at': answer.created_at.strftime("%H:%M"),
                    'likes_count': answer.likes_count,
                    'is_correct': answer.is_correct
                }

                channel = f"question_{question_id}"
                publish_to_channel(channel, {
                    'type': 'new_answer',
                    'answer': answer_data
                })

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


@login_required
@require_POST
def like_question(request, question_id):
    try:
        data = json.loads(request.body)
        value = int(data.get('value'))

        if value not in [1, -1]:
            return JsonResponse({'error': 'Invalid value'}, status=400)

        question = Question.objects.get(id=question_id)
        existing_vote = Like.objects.filter(
            user=request.user,
            question=question
        ).first()

        with transaction.atomic():
            if existing_vote:
                if existing_vote.value == value:
                    existing_vote.delete()
                    if value == 1:
                        question.likes_count -= 1
                    else:
                        pass
                else:
                    existing_vote.value = value
                    existing_vote.save()
            else:
                Like.objects.create(
                    user=request.user,
                    question=question,
                    value=value
                )
                if value == 1:
                    question.likes_count += 1

            question.save()

            return JsonResponse({
                'success': True,
                'rating': question.get_rating(),
                'likes_count': question.get_likes_count(),
                'user_vote': value if not existing_vote or existing_vote.value != value else None
            })

    except Question.DoesNotExist:
        return JsonResponse({'error': 'Question not found'}, status=404)
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)


@login_required
@require_POST
def like_answer(request, answer_id):
    try:
        data = json.loads(request.body)
        value = int(data.get('value'))

        if value not in [1, -1]:
            return JsonResponse({'error': 'Invalid value'}, status=400)

        answer = Answer.objects.get(id=answer_id)
        existing_vote = Like.objects.filter(
            user=request.user,
            answer=answer
        ).first()

        with transaction.atomic():
            if existing_vote:
                if existing_vote.value == value:
                    existing_vote.delete()
                else:
                    existing_vote.value = value
                    existing_vote.save()
            else:
                Like.objects.create(
                    user=request.user,
                    answer=answer,
                    value=value
                )

            return JsonResponse({
                'success': True,
                'rating': answer.get_rating(),
                'user_vote': value if not existing_vote or existing_vote.value != value else None
            })

    except Answer.DoesNotExist:
        return JsonResponse({'error': 'Answer not found'}, status=404)
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)


@login_required
@require_POST
def mark_correct_answer(request, question_id):
    try:
        data = json.loads(request.body)
        answer_id = data.get('answer_id')

        question = Question.objects.get(id=question_id)
        answer = Answer.objects.get(id=answer_id, question=question)

        if request.user != question.author:
            return JsonResponse({'error': 'Only question author can mark correct answer'}, status=403)

        with transaction.atomic():
            Answer.objects.filter(question=question, is_correct=True).update(is_correct=False)
            answer.is_correct = True
            answer.save()

            return JsonResponse({
                'success': True,
                'answer_id': answer.id,
                'is_correct': True
            })

    except Question.DoesNotExist:
        return JsonResponse({'error': 'Question not found'}, status=404)
    except Answer.DoesNotExist:
        return JsonResponse({'error': 'Answer not found'}, status=404)
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)


def search_suggestions(request):
    query = request.GET.get('q', '').strip()

    if len(query) < 2:
        return JsonResponse({'results': []})
    questions = Question.objects.filter(
        Q(title__icontains=query) | Q(text__icontains=query)
    ).select_related('author')[:10]

    results = [
        {
            'id': q.id,
            'title': q.title,
            'content': q.text[:100] + '...' if len(q.text) > 100 else q.text,
            'url': reverse('question_detail', args=[q.id])
        }
        for q in questions
    ]
    return JsonResponse({'results': results})