from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from django.core.management import CommandError

User = get_user_model()

class Command(BaseCommand):
    help = 'Create an instructor user for testing'

    def add_arguments(self, parser):
        parser.add_argument('--username', type=str, required=True, help='Username for the instructor')
        parser.add_argument('--email', type=str, required=True, help='Email for the instructor')
        parser.add_argument('--password', type=str, required=True, help='Password for the instructor')

    def handle(self, *args, **options):
        username = options['username']
        email = options['email']
        password = options['password']
        
        # Check if user already exists
        if User.objects.filter(username=username).exists():
            raise CommandError(f'User with username "{username}" already exists')
        
        if User.objects.filter(email=email).exists():
            raise CommandError(f'User with email "{email}" already exists')
        
        # Create the instructor user
        user = User.objects.create_user(
            username=username,
            email=email,
            password=password,
            role='instructor'
        )
        
        self.stdout.write(
            self.style.SUCCESS(
                f'Successfully created instructor user "{username}" with email "{email}"'
            )
        )
        self.stdout.write(
            f'Login credentials:\n'
            f'  Username: {username}\n'
            f'  Password: {password}\n'
            f'  Role: {user.get_role_display()}'
        )