from .tasks import celery

# Start Celery worker: celery -A app.tasks.celery worker --loglevel=info

if __name__ == '__main__':
    celery.start()