from django.core.management.base import BaseCommand

from events.models import Category, Event

SAMPLE_DATA = [
    {
        'category': 'Rock Concert',
        'title': 'Bodyslam Live in Arena',
        'description': 'คอนเสิร์ตใหญ่เต็มรูปแบบ',
        'price': '2500.00',
        'available_tickets': 50,
    },
    {
        'category': 'T-Pop Festival',
        'title': 'Ubon Music Fest 2026',
        'description': 'เทศกาลดนตรีฤดูหนาว',
        'price': '1200.00',
        'available_tickets': 5,
    },
]


class Command(BaseCommand):
    help = 'Create sample categories and events for the Lab 5 demo.'

    def handle(self, *args, **options):
        for item in SAMPLE_DATA:
            category, _ = Category.objects.get_or_create(name=item['category'])
            event, created = Event.objects.get_or_create(
                title=item['title'],
                defaults={
                    'category': category,
                    'description': item['description'],
                    'price': item['price'],
                    'available_tickets': item['available_tickets'],
                },
            )
            status = 'created' if created else 'already exists'
            self.stdout.write(f'  {event.title} ({status})')

        self.stdout.write(self.style.SUCCESS('Sample data is ready.'))
