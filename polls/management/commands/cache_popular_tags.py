from django.core.management import BaseCommand
from django.core.cache import cache
from django.db.models import Count
from datetime import datetime, timedelta
from polls.models import Tag


class Command(BaseCommand):
    help = 'Кэширование популярных тегов за последние 3 месяца'

    def handle(self, *args, **options):
        three_months_ago = datetime.now() - timedelta(days=90)

        # Популярные теги за последние 3 месяца
        popular_tags = Tag.objects.filter(
            question__created_at__gte=three_months_ago
        ).annotate(
            question_count=Count('question')
        ).distinct().order_by('-question_count')[:10]

        tags_data = [
            {
                'id': tag.id,
                'name': tag.name,
                'count': tag.question_count
            }
            for tag in popular_tags
        ]

        cache.set('popular_tags', tags_data, 3600)  # 1 час
        self.stdout.write(
            self.style.SUCCESS(f'Кэшировано {len(tags_data)} популярных тегов')
        )