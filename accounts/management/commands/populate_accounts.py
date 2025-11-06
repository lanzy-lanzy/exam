from pathlib import Path
import re

from django.core.management.base import BaseCommand, CommandError
from django.contrib.auth import get_user_model


class Command(BaseCommand):
    help = 'Populate users from credentials.md located at project root'

    def add_arguments(self, parser):
        parser.add_argument(
            '--path',
            dest='path',
            help='Path to credentials.md',
            default=str(Path(__file__).resolve().parents[3] / 'credentials.md')
        )
        parser.add_argument(
            '--dry-run',
            action='store_true',
            help='Parse and show what would be created without saving'
        )

    def handle(self, *args, **options):
        path = Path(options['path'])
        dry_run = options['dry_run']

        if not path.exists():
            raise CommandError(f"credentials file not found at {path}")

        text = path.read_text(encoding='utf-8')

        # Simple section-based parser: locate each section title and slice until the next title
        sections = {
            'Admin/Superuser Accounts': 'admin',
            'Instructor Accounts': 'instructor',
            'Student Accounts': 'student'
        }

        users = []
        # Precompute title indices
        title_indices = {}
        for title in sections.keys():
            idx = text.find(title)
            if idx != -1:
                title_indices[title] = idx

        sorted_titles = sorted(title_indices.items(), key=lambda x: x[1])
        for i, (title, idx) in enumerate(sorted_titles):
            role = sections.get(title)
            start = idx + len(title)
            # determine end as the next title index or EOF
            end = len(text)
            if i + 1 < len(sorted_titles):
                end = sorted_titles[i + 1][1]

            block = text[start:end].strip()
            if not block:
                continue

            lines = [l.strip() for l in block.splitlines() if l.strip()]

            # If the block uses 'Username:' style key/value pairs
            if any(re.match(r'(?i)^username\s*:', ln) for ln in lines):
                groups = []
                current = []
                for ln in lines:
                    if re.match(r'(?i)^username\s*:', ln) and current:
                        groups.append(current)
                        current = [ln]
                    else:
                        current.append(ln)
                if current:
                    groups.append(current)

                for grp in groups:
                    kv = {}
                    for ln in grp:
                        if ':' in ln:
                            k, v = [p.strip() for p in ln.split(':', 1)]
                            kv[k.lower()] = v

                    username = kv.get('username')
                    if not username:
                        continue
                    users.append({
                        'username': username,
                        'password': kv.get('password', 'password123'),
                        'email': kv.get('email', f"{username}@example.com"),
                        'role': role,
                    })

            else:
                # Otherwise treat each non-empty line as a username
                for ln in lines:
                    uname = ln.split()[0]
                    users.append({
                        'username': uname,
                        'password': 'password123',
                        'email': f'{uname}@example.com',
                        'role': role,
                    })

        User = get_user_model()
        created = []
        skipped = []

        for u in users:
            username = u['username']
            if not username:
                continue
            try:
                existing = User.objects.filter(username=username).first()
            except Exception as e:
                raise CommandError(f"Database access error: {e}")

            if existing:
                skipped.append(username)
                self.stdout.write(self.style.NOTICE(f"Skipping existing user: {username}"))
                continue

            if dry_run:
                self.stdout.write(f"Would create: {username} role={u['role']} email={u['email']}")
                created.append(username)
                continue

            user = User(username=username, email=u['email'])
            # set role if field exists
            if hasattr(user, 'role'):
                user.role = u['role']

            user.set_password(u['password'])
            # If creating an admin/superuser, make staff and superuser flags
            if u['role'] == 'admin':
                user.is_staff = True
                user.is_superuser = True

            user.save()
            created.append(username)
            self.stdout.write(self.style.SUCCESS(f"Created user: {username} ({u['role']})"))

        self.stdout.write(self.style.SUCCESS(f"Done. created={len(created)} skipped={len(skipped)}"))
