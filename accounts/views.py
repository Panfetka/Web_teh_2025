from django.shortcuts import render, redirect
from django.contrib import messages, auth
from django.contrib.auth.decorators import login_required
from django.urls import reverse, reverse_lazy

from polls.views import get_sidebar_data
from .forms import LoginForm, SignupForm, ProfileEditForm


def login_view(request):
    if request.user.is_authenticated:
        next_url = request.GET.get('next', reverse('index'))
        return redirect(next_url)

    if request.method == "POST":
        form = LoginForm(request, data=request.POST)

        if form.is_valid():
            user = form.get_user()
            auth.login(request, user)
            next_url = request.POST.get('next', request.GET.get('next', ''))
            redirect_url = next_url if next_url else reverse('index')
            return redirect(redirect_url)
        else:
            messages.error(
                request,
                'Пожалуйста, исправьте ошибки в форме.')
    else:
        form = LoginForm(request=request)
    next_url = request.GET.get('next', '')
    context = {
        'form': form,
        'next': next_url,
    }
    return render(request, "public/login.html", context)


def signup_view(request):
    if request.user.is_authenticated:
        return redirect(reverse('index'))

    if request.method == "POST":
        form = SignupForm(request.POST)
        if form.is_valid():
            try:
                user = form.save()
                auth.login(request, user)
                messages.success(request, 'Регистрация прошла успешно!')
                next_url = request.POST.get('next', request.GET.get('next', ''))
                redirect_url = next_url if next_url else reverse('index')
                return redirect(redirect_url)
            except Exception as e:
                import logging
                logger = logging.getLogger(__name__)
                logger.error(f"Registration error: {e}")
                messages.error(
                    request,
                    'Произошла ошибка при регистрации. Попробуйте позже.')
        else:
            messages.error(
                request,
                'Пожалуйста, исправьте ошибки в форме.')
        next_url = request.GET.get('next', '')
        context = {
            'form': form,
            'next': next_url
        }
        return render(request, "public/register.html", context)
    else:
        form = SignupForm()
    next_url = request.GET.get('next', '')
    context = {
        'form': form,
        'next': next_url
    }
    return render(request, "public/register.html", context)



def logout_view(request):
    next_url = request.GET.get('next', request.META.get('HTTP_REFERER', reverse('index')))
    auth.logout(request)
    return redirect(next_url)


@login_required(login_url=reverse_lazy('accounts:login'))
def settings_view(request):
    profile = request.user.profile

    if request.method == "POST":
        form = ProfileEditForm(
            request.POST,
            request.FILES,
            user=request.user,
            instance=profile
        )

        if form.is_valid():
            try:
                form.save()
                messages.success(request, 'Профиль успешно обновлен!')
                return redirect(reverse('accounts:settings'))
            except Exception as e:
                import logging
                logger = logging.getLogger(__name__)
                logger.error(f"Error saving profile: {e}")
                messages.error(
                    request,
                    'Произошла ошибка при сохранении профиля. Попробуйте позже.')
        else:
            messages.error(
                request,
                'Пожалуйста, исправьте ошибки в форме.')
    else:
        form = ProfileEditForm(
            user=request.user,
            instance=profile
        )

    sidebar_data = get_sidebar_data()
    context = {
        'form': form,
        **sidebar_data}
    return render(request, "public/settings.html", context)

