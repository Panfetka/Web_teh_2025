from django.core.management import BaseCommand
from django.core.cache import cache
from django.db.models import Count, Sum, Q
from datetime import datetime, timedelta
from django.contrib.auth import get_user_model
from polls.models import Question, Answer


class Command(BaseCommand):
    help = 'Кэширование лучших пользователей за последнюю неделю'

    def handle(self, *args, **options):
        User = get_user_model()
        week_ago = datetime.now() - timedelta(days=7)

        # Лучшие пользователи за последнюю неделю
        best_users = User.objects.annotate(
            question_score=Count(
                'question',
                filter=Q(question__created_at__gte=week_ago)
            ),
            answer_score=Count(
                'answer',
                filter=Q(answer__created_at__gte=week_ago)
            ),
            total_score=Count(
                'question',
                filter=Q(question__created_at__gte=week_ago)
            ) + Count(
                'answer',
                filter=Q(answer__created_at__gte=week_ago)
            )
        ).filter(
            total_score__gt=0
        ).order_by('-total_score')[:10]

        users_data = [
            {
                'id': user.id,
                'username': user.username,
                'score': user.total_score
            }
            for user in best_users
        ]

        cache.set('best_users', users_data, 3600)  # 1 час
        self.stdout.write(
            self.style.SUCCESS(f'Кэшировано {len(users_data)} лучших пользователей')
        )