from django import forms
from django.forms import inlineformset_factory
from .models import Question, Choice, Profile # Импорт моделей
from django.contrib.auth.models import User
from django.forms import inlineformset_factory
from .models import Question, Choice
from django.contrib.auth.models import User
from django.contrib.auth.forms import UserCreationForm
from .models import Profile
from django.forms import inlineformset_factory, ModelForm

ChoiceFormset = inlineformset_factory(
    parent_model=Question,
    model=Choice,
    fields=('choice_text',),
    extra=3,
    min_num=2,
    validate_min=True,
    can_delete=False # Не разрешаем удаление существующих вариантов на этой странице
)

class QuestionForm(forms.ModelForm):
    class Meta:
        model = Question
        # Поля, которые пользователь будет заполнять
        fields = ['question_text', 'description', 'image', 'end_date']


        widgets = {
            'end_date': forms.DateTimeInput(attrs={'type': 'datetime-local'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs.update({'class': 'form-control'})

# Форма регистрации
class UserRegisterForm(UserCreationForm):
    email = forms.EmailField(required=True)
    avatar = forms.ImageField(required=True, label='Аватар')

    class Meta:
        model = User
        fields = ['username', 'email']

    def save(self, commit=True):
        user = super().save(commit=False)
        user.email = self.cleaned_data['email']
        if commit:
            user.save()
            # Создаем профиль сразу с аватаром
            avatar = self.cleaned_data.get('avatar')
            Profile.objects.create(user=user, avatar=avatar)
        return user

# Форма редактирования пользователя (Имя, Email)
class UserUpdateForm(forms.ModelForm):
    email = forms.EmailField()

    class Meta:
        model = User
        fields = ['username', 'email', 'first_name', 'last_name']

# Форма редактирования профиля (Аватар, Био)
class ProfileUpdateForm(forms.ModelForm):
    class Meta:
        model = Profile
        fields = ['avatar', 'bio']