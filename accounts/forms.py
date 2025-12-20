from django import forms
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm
from django.contrib.auth.models import User
from polls.models import Profile, Question, Answer, Tag
from django.contrib.auth.models import User
from django.db import transaction


class LoginForm(AuthenticationForm):
    def __init__(self, *args, **kwargs):
        self.request = kwargs.pop('request', None)
        super().__init__(*args, **kwargs)
        self.fields['username'].widget.attrs.update({
            'class': 'form-control',
            'placeholder': 'Username'
        })
        self.fields['password'].widget.attrs.update({
            'class': 'form-control',
            'placeholder': 'Password'
        })

    def clean(self):
        cleaned_data = super().clean()
        username = cleaned_data.get('username')
        password = cleaned_data.get('password')

        if username and password and self.request:
            user = self.authenticate(self.request, username=username, password=password)
            if user is None:
                raise forms.ValidationError(
                    self.error_messages['invalid_login'],
                    code='invalid_login',
                    params={'username': self.username_field.verbose_name},
                )
            else:
                self.confirm_login_allowed(user)
                cleaned_data['user'] = user
        return cleaned_data

    def authenticate(self, request, username, password):
        from django.contrib import auth
        return auth.authenticate(request, username=username, password=password)

    def get_user(self):
        return self.cleaned_data.get('user')



class SignupForm(UserCreationForm):
    email = forms.EmailField(
        required=True,
        widget=forms.EmailInput(attrs={
            'class': 'form-control',
            'placeholder': 'Email'
        })
    )

    class Meta:
        model = User
        fields = ['username', 'email', 'password1', 'password2']

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['username'].widget.attrs.update({
            'class': 'form-control',
            'placeholder': 'Username'
        })
        self.fields['password1'].widget.attrs.update({
            'class': 'form-control',
            'placeholder': 'Password'
        })
        self.fields['password2'].widget.attrs.update({
            'class': 'form-control',
            'placeholder': 'Confirm Password'
        })

    def clean_email(self):
        email = self.cleaned_data.get('email')
        if email and User.objects.filter(email=email).exists():
            raise forms.ValidationError("Пользователь с таким email уже существует.")
        return email

    @transaction.atomic
    def save(self, commit=True):
        user = super().save(commit=False)
        user.email = self.cleaned_data['email']
        if commit:
            try:
                user.save()
                Profile.objects.get_or_create(user=user)
            except Exception as e:
                import logging
                logger = logging.getLogger(__name__)
                logger.error(f"Error creating user/profile: {e}")
                raise
        return user


class ProfileEditForm(forms.ModelForm):
    email = forms.EmailField(
        required=True,
        widget=forms.EmailInput(attrs={
            'class': 'form-control',
            'placeholder': 'Email'
        })
    )
    bio = forms.CharField(
        required=False,
        widget=forms.Textarea(attrs={
            'class': 'form-control',
            'placeholder': 'About yourself',
            'rows': 4
        }),
        max_length=2000,
        help_text="Максимум 2000 символов"
    )

    class Meta:
        model = Profile
        fields = ['avatar', 'bio']
        widgets = {
            'avatar': forms.FileInput(attrs={
                'class': 'form-control'
            })
        }

    def __init__(self, *args, **kwargs):
        self.user = kwargs.pop('user', None)
        super().__init__(*args, **kwargs)

        if self.user:
            self.fields['email'].initial = self.user.email

    def clean_bio(self):
        bio = self.cleaned_data.get('bio')

        if bio:
            if len(bio) > 2000:
                raise forms.ValidationError(
                    "Описание не может превышать 2000 символов. "
                    f"Сейчас: {len(bio)} символов."
                )

            if len(bio.strip()) < 3 and len(bio.strip()) > 0:
                raise forms.ValidationError(
                    "Описание слишком короткое. Минимум 3 символа."
                )

            if bio and bio.strip() == '':
                return ''
        return bio

    def clean_avatar(self):
        avatar = self.cleaned_data.get('avatar')
        if avatar:
            max_size = 5 * 1024 * 1024  # 5MB
            if avatar.size > max_size:
                raise forms.ValidationError(
                    f"Размер файла не должен превышать 5MB. "
                    f"Текущий размер: {avatar.size / 1024 / 1024:.1f}MB"
                )

            allowed_types = ['image/jpeg', 'image/png', 'image/gif', 'image/webp']
            if avatar.content_type not in allowed_types:
                raise forms.ValidationError(
                    "Поддерживаются только изображения: JPEG, PNG, GIF, WebP"
                )

            allowed_extensions = ['.jpg', '.jpeg', '.png', '.gif', '.webp']
            import os
            ext = os.path.splitext(avatar.name)[1].lower()
            if ext not in allowed_extensions:
                raise forms.ValidationError(
                    "Недопустимое расширение файла. "
                    "Используйте: .jpg, .jpeg, .png, .gif, .webp"
                )
        return avatar

    @transaction.atomic
    def save(self, commit=True):
        if self.user and 'email' in self.cleaned_data:
            email = self.cleaned_data['email']

            if (email != self.user.email and
                    User.objects.filter(email=email).exclude(pk=self.user.pk).exists()):
                raise forms.ValidationError({
                    'email': "Этот email уже используется другим пользователем."
                })

            self.user.email = email
            self.user.save()

        profile = super().save(commit=commit)
        return profile