import datetime
from django.db import models
from django.utils import timezone
from django.contrib.auth.models import User

# 1. Профиль пользователя (Требование: Аватар, редактирование)
class Profile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile')
    avatar = models.ImageField(upload_to='avatars/', default='avatars/default.png', verbose_name='Аватар')
    bio = models.TextField(max_length=500, blank=True, verbose_name='О себе')

    def __str__(self):
        return f'Профиль пользователя {self.user.username}'

# 2. Вопрос (Требование: Описание, Картинка, Время жизни)
class Question(models.Model):
    author = models.ForeignKey(User, on_delete=models.CASCADE, related_name='questions', null=True, blank=True)

    question_text = models.CharField(max_length=200, verbose_name='Заголовок вопроса')
    description = models.TextField(verbose_name='Полное описание вопроса', blank=True)
    image = models.ImageField(upload_to='questions/', blank=True, null=True, verbose_name='Изображение')
    pub_date = models.DateTimeField('Дата публикации')
    end_date = models.DateTimeField('Дата окончания голосования', null=True, blank=True)

    def __str__(self):
        return self.question_text

    def was_published_recently(self):
        now = timezone.now()
        return now - datetime.timedelta(days=1) <= self.pub_date <= now

    def is_active(self):
        now = timezone.now()
        if self.end_date:
            return self.pub_date <= now <= self.end_date
        return self.pub_date <= now

    def get_total_votes(self):
        return self.choice_set.aggregate(models.Sum('votes'))['votes__sum'] or 0

    def __str__(self):
        return self.question_text

class Choice(models.Model):
    question = models.ForeignKey(Question, on_delete=models.CASCADE)
    choice_text = models.CharField(max_length=200)
    votes = models.IntegerField(default=0)

    def get_percentage(self):

        total = self.question.get_total_votes()
        if total > 0:
            return round((self.votes / total) * 100, 1)
        return 0

    def __str__(self):
        return self.choice_text

# 3. Модель голоса (Требование: Голосовать один раз)
class Vote(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    question = models.ForeignKey(Question, on_delete=models.CASCADE)
    choice = models.ForeignKey(Choice, on_delete=models.CASCADE)
    timestamp = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ['user', 'question']  # Уникальность пары Пользователь-Вопрос