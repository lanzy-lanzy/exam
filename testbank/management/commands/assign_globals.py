from django.core.management.base import BaseCommand, CommandError
from django.contrib.auth import get_user_model
from testbank.models import Topic, BloomLevel

User = get_user_model()


class Command(BaseCommand):
    help = 'Assign Topics and BloomLevels with NULL created_by to a specified user (or first admin)'

    def add_arguments(self, parser):
        parser.add_argument('--username', type=str, help='Username to assign ownership to')
        parser.add_argument('--assign-to-admin', action='store_true', help='Assign to the first admin user if username is not provided')
        parser.add_argument('--models', choices=['topics', 'blooms', 'both'], default='both', help='Which models to assign')

    def handle(self, *args, **options):
        username = options.get('username')
        assign_to_admin = options.get('assign_to_admin')
        which = options.get('models')

        user = None
        if username:
            try:
                user = User.objects.get(username=username)
            except User.DoesNotExist:
                raise CommandError(f'User with username "{username}" not found')
        elif assign_to_admin:
            user = User.objects.filter(role='admin').first()
            if not user:
                raise CommandError('No admin user found to assign to')
        else:
            raise CommandError('Provide either --username or --assign-to-admin')

        self.stdout.write(self.style.WARNING(f'Assigning NULL-owner objects to user: {user.username}'))

        if which in ('topics', 'both'):
            q = Topic.objects.filter(created_by__isnull=True)
            count = q.count()
            q.update(created_by=user)
            self.stdout.write(self.style.SUCCESS(f'Assigned {count} Topic(s)'))

        if which in ('blooms', 'both'):
            q = BloomLevel.objects.filter(created_by__isnull=True)
            count = q.count()
            q.update(created_by=user)
            self.stdout.write(self.style.SUCCESS(f'Assigned {count} BloomLevel(s)'))

        self.stdout.write(self.style.SUCCESS('Done.'))
