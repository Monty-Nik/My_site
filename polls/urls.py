
from django.urls import re_path
from . import views
from .views import QuestionCreateView

app_name = 'polls'
urlpatterns = [
    re_path(r'^$', views.IndexView.as_view(), name='index'),
    re_path(r'^create/$', QuestionCreateView.as_view(), name='question_create'),
    re_path(r'^(?P<pk>[0-9]+)/$', views.DetailView.as_view(), name='detail'),
    re_path(r'^(?P<pk>[0-9]+)/results/$', views.ResultsView.as_view(), name='results'),
    re_path(r'^(?P<question_id>[0-9]+)/vote/$', views.vote, name='vote'),
    re_path(r'^register/$', views.register, name='register'),
    re_path(r'^profile/$', views.profile, name='profile'),
    re_path(r'^profile/delete/$', views.delete_profile, name='delete_profile'),
]