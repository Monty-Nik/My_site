from django.shortcuts import render, get_object_or_404, redirect
from django.http import HttpResponseRedirect
from django.urls import reverse
from django.views import generic
from django.utils import timezone
from django.contrib.auth.decorators import login_required
from django.contrib.auth import login
from django.contrib import messages
from django.db.models import F
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.views.generic.edit import CreateView
from django.db.models import Q
from django.db import transaction # Для атомарных операций



# Импорты моделей и форм (объединены):
from .models import Question, Choice, Vote
from .forms import QuestionForm, ChoiceFormset, UserRegisterForm, UserUpdateForm, ProfileUpdateForm

class QuestionCreateView(LoginRequiredMixin, UserPassesTestMixin, CreateView):
    model = Question
    form_class = QuestionForm
    template_name = 'polls/question_create.html'
    success_url = '/polls/'

    def get_context_data(self, **kwargs):
        data = super().get_context_data(**kwargs)
        if self.request.POST:
            data['choice_formset'] = ChoiceFormset(self.request.POST, instance=self.object)
        else:
            data['choice_formset'] = ChoiceFormset(instance=self.object)
        return data

    def form_valid(self, form):
        context = self.get_context_data()
        choice_formset = context['choice_formset']
        form.instance.author = self.request.user
        form.instance.pub_date = timezone.now()
        with transaction.atomic():
            # Сохраняем Question
            self.object = form.save()
            if choice_formset.is_valid():
                choice_formset.instance = self.object
                choice_formset.save()
            else:
                return self.form_invalid(form)

        return super().form_valid(form)

    # Проверка, разрешающая доступ только администраторам или персоналу
    def test_func(self):
        return self.request.user.is_staff

class IndexView(generic.ListView):
    template_name = 'polls/index.html'
    context_object_name = 'latest_question_list'

    def get_queryset(self):
        now = timezone.now()
        return Question.objects.filter(
            Q(end_date__gte=now) | Q(end_date__isnull=True),  # <--- Используем Q
            pub_date__lte=now
        ).order_by('-pub_date')[:5]


class DetailView(generic.DetailView):
    model = Question
    template_name = 'polls/detail.html'

    def get_queryset(self):
        if self.request.user.is_staff:
            return Question.objects.all()
        return Question.objects.filter(pub_date__lte=timezone.now())


class ResultsView(generic.DetailView):
    model = Question
    template_name = 'polls/results.html'


@login_required  # Требует входа в систему
def vote(request, question_id):
    question = get_object_or_404(Question, pk=question_id)

    # Проверка: голосовал ли уже этот пользователь?
    if Vote.objects.filter(user=request.user, question=question).exists():
        return render(request, 'polls/detail.html', {
            'question': question,
            'error_message': "Вы уже голосовали в этом опросе.",
        })

    try:
        selected_choice = question.choice_set.get(pk=request.POST['choice'])
    except (KeyError, Choice.DoesNotExist):
        return render(request, 'polls/detail.html', {
            'question': question,
            'error_message': "Вы не сделали выбор.",
        })
    else:
        # Атомарное обновление для защиты
        selected_choice.votes = F('votes') + 1
        selected_choice.save()

        # Записываем факт голосования
        Vote.objects.create(user=request.user, question=question, choice=selected_choice)

        return HttpResponseRedirect(reverse('polls:results', args=(question.id,)))


# Представления для Профиля

def register(request):
    if request.method == 'POST':
        form = UserRegisterForm(request.POST, request.FILES)
        if form.is_valid():
            user = form.save()
            login(request, user)  # Автоматический вход после регистрации
            messages.success(request, 'Вы успешно зарегистрировались!')
            return redirect('polls:profile')
    else:
        form = UserRegisterForm()
    return render(request, 'polls/register.html', {'form': form})


@login_required
def profile(request):
    if request.method == 'POST':
        u_form = UserUpdateForm(request.POST, instance=request.user)
        p_form = ProfileUpdateForm(request.POST, request.FILES, instance=request.user.profile)

        if u_form.is_valid() and p_form.is_valid():
            u_form.save()
            p_form.save()
            messages.success(request, 'Ваш профиль обновлен!')
            return redirect('polls:profile')
    else:
        u_form = UserUpdateForm(instance=request.user)
        # Обработка случая, если профиль не был создан ранее (для старых юзеров)
        if not hasattr(request.user, 'profile'):
            from .models import Profile
            Profile.objects.create(user=request.user)

        p_form = ProfileUpdateForm(instance=request.user.profile)

    context = {
        'u_form': u_form,
        'p_form': p_form
    }
    return render(request, 'polls/profile.html', context)


@login_required
def delete_profile(request):
    if request.method == 'POST':
        user = request.user
        user.delete()
        messages.info(request, "Ваш профиль был удален.")
        return redirect('polls:index')
    return render(request, 'polls/delete_profile_confirm.html')