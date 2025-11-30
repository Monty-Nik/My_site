from django.test import TestCase
from django.utils import timezone
from datetime import timedelta
from django.urls import reverse
from django.contrib.auth.models import User
from .models import Question, Choice


def create_question(question_text, days_offset, end_days_offset=None):
    time = timezone.now() + timedelta(days=days_offset)

    end_date = None
    if end_days_offset is not None:
        end_date = timezone.now() + timedelta(days=end_days_offset)

    return Question.objects.create(
        question_text=question_text,
        pub_date=time,
        end_date=end_date,
    )


class QuestionModelTests(TestCase):
    def test_was_published_recently_with_future_question(self):
        """was_published_recently() должен вернуть False для вопросов в будущем."""
        future_question = create_question("Future question.", 30)
        self.assertIs(future_question.was_published_recently(), False)

    def test_was_published_recently_with_old_question(self):
        """was_published_recently() должен вернуть False для вопросов старше 1 дня."""
        old_question = create_question("Old question.", -1, hours=-1)
        self.assertIs(old_question.was_published_recently(), False)

    def test_was_published_recently_with_recent_question(self):
        """was_published_recently() должен вернуть True для вопросов, опубликованных недавно."""
        recent_question = create_question("Recent question.", -1, minutes=-1)
        self.assertIs(recent_question.was_published_recently(), True)

    def test_is_active_with_end_date(self):
        """is_active() должен вернуть True, если end_date в будущем."""
        active_question = create_question("Active question.", -1, end_days_offset=1)
        self.assertIs(active_question.is_active(), True)

    def test_is_active_with_expired_date(self):
        """is_active() должен вернуть False, если end_date в прошлом."""
        expired_question = create_question("Expired question.", -10, end_days_offset=-1)
        self.assertIs(expired_question.is_active(), False)

    def test_is_active_without_end_date(self):
        """is_active() должен вернуть True, если end_date отсутствует (голосование бессрочное)."""
        timeless_question = create_question("Timeless question.", -10, end_days_offset=None)
        self.assertIs(timeless_question.is_active(), True)

class QuestionIndexViewTests(TestCase):
    def setUp(self):
        self.admin_user = User.objects.create_user(
            username='admin',
            email='admin@test.com',
            password='password',
            is_staff=True
        )
        self.client.login(username='admin', password='password')

    def test_no_questions(self):
        """Если нет вопросов, должно отображаться соответствующее сообщение."""
        response = self.client.get(reverse('polls:index'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Нет доступных опросов.")
        self.assertQuerySetEqual(response.context['latest_question_list'], [])

    def test_past_question(self):
        """Вопросы с pub_date в прошлом должны отображаться."""
        question = create_question("Past question.", -5)
        response = self.client.get(reverse('polls:index'))
        self.assertQuerySetEqual(
            response.context['latest_question_list'],
            [question],
        )

    def test_future_question_not_displayed(self):
        """Вопросы с pub_date в будущем не должны отображаться."""
        create_question("Future question.", 5)
        response = self.client.get(reverse('polls:index'))
        self.assertContains(response, "Нет доступных опросов.")
        self.assertQuerySetEqual(response.context['latest_question_list'], [])

    def test_expired_question_not_displayed(self):
        """Вопросы, у которых end_date в прошлом, не должны отображаться."""
        create_question("Expired question.", -10, end_days_offset=-1)
        response = self.client.get(reverse('polls:index'))
        self.assertContains(response, "Нет доступных опросов.")
        self.assertQuerySetEqual(response.context['latest_question_list'], [])

    def test_active_and_future_questions_mixed(self):
        """Отображаются только активные вопросы, вопросы в будущем игнорируются."""
        active_q = create_question("Active question.", -1)
        create_question("Future question.", 5)  # Не отобразится

        response = self.client.get(reverse('polls:index'))
        self.assertQuerySetEqual(
            response.context['latest_question_list'],
            [active_q],
        )


class QuestionDetailViewTests(TestCase):
    def test_future_question(self):
        """Детальное представление вопроса с pub_date в будущем должно возвращать 404."""
        future_question = create_question("Future question.", 5)
        url = reverse('polls:detail', args=(future_question.id,))
        response = self.client.get(url)
        self.assertEqual(response.status_code, 404)

    def test_past_question(self):
        """Детальное представление вопроса с pub_date в прошлом должно отображаться."""
        past_question = create_question("Past question.", -5)
        url = reverse('polls:detail', args=(past_question.id,))
        response = self.client.get(url)
        self.assertContains(response, past_question.question_text)


class QuestionCreateViewTests(TestCase):
    def setUp(self):
        # Создаем пользователей
        self.admin_user = User.objects.create_user(
            username='admin', password='password', is_staff=True
        )
        self.normal_user = User.objects.create_user(
            username='user', password='password', is_staff=False
        )
        self.url = reverse('polls:question_create')

    def test_unauthenticated_user(self):
        """Неаутентифицированный пользователь должен быть перенаправлен на страницу входа."""
        response = self.client.get(self.url)
        # 302 - код перенаправления
        self.assertEqual(response.status_code, 302)
        self.assertTrue(response.url.startswith(reverse('login')))

    def test_normal_user_access(self):
        """Обычный пользователь (не staff) должен получить 403 (Forbidden)."""
        self.client.login(username='user', password='password')
        response = self.client.get(self.url)
        # 403 - код "Запрещено" (потому что UserPassesTestMixin)
        self.assertEqual(response.status_code, 403)

    def test_admin_user_access(self):
        """Администратор (staff) должен иметь доступ к странице создания."""
        self.client.login(username='admin', password='password')
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)  # 200 - Успех
        self.assertContains(response, "Создать новый опрос")

    def test_admin_can_create_question(self):
        """Администратор может успешно создать вопрос и варианты ответов."""
        self.client.login(username='admin', password='password')


        response = self.client.post(self.url, {
            'question_text': 'Какой ваш любимый фреймворк?',
            'description': 'Нужно выбрать один вариант.',
            'pub_date': timezone.now(),
            'choice_formset-TOTAL_FORMS': 3,
            'choice_formset-INITIAL_FORMS': 0,
            'choice_formset-MIN_NUM_FORMS': 2,
            'choice_formset-MAX_NUM_FORMS': 1000,

            'choice_formset-0-choice_text': 'Django',
            'choice_formset-1-choice_text': 'Flask',
            'choice_formset-2-choice_text': 'Pyramid',
        }, follow=True)

        self.assertEqual(response.status_code, 200)

        self.assertTrue(Question.objects.filter(question_text='Какой ваш любимый фреймворк?').exists())
        new_question = Question.objects.get(question_text='Какой ваш любимый фреймворк?')

        self.assertEqual(new_question.choice_set.count(), 3)