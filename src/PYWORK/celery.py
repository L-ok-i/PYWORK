#uv run celery -A PYWORK worker -l info --pool=solo
#uv run celery -A PYWORK beat -l info
import os
from celery import Celery

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'PYWORK.settings')

app = Celery('PYWORK')

app.config_from_object('django.conf:settings', namespace='CELERY')
app.autodiscover_tasks()