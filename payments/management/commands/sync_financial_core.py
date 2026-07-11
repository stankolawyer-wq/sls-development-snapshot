from django.core.management.base import BaseCommand

from intakes.models import Intake
from cases.models import Case
from payments.models import Payment


class Command(BaseCommand):
    help = "Синхронізує консультації, разові послуги та судові збори з єдиним реєстром Payment."

    def handle(self, *args, **options):
        intakes_count = 0
        cases_count = 0

        for intake in Intake.objects.filter(intake_type__in=["consultation", "single_service"]):
            intake.sync_payment()
            intakes_count += 1

        for case in Case.objects.all():
            case.sync_payments()
            cases_count += 1

        payments_count = Payment.objects.count()

        self.stdout.write(self.style.SUCCESS(
            f"Financial Core sync completed. Intakes: {intakes_count}; Cases: {cases_count}; Payments total: {payments_count}."
        ))
