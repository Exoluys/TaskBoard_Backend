from django.core.management.base import BaseCommand

from tasks.reminders import dispatch_due_reminders


class Command(BaseCommand):
    help = "Dispatch due task reminders as in-app notifications."

    def handle(self, *args, **options):
        count = dispatch_due_reminders()
        self.stdout.write(self.style.SUCCESS(f"Dispatched {count} due reminder(s)."))
