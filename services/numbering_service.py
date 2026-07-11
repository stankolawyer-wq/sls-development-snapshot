from django.utils import timezone


class NumberingService:
    @staticmethod
    def current_year():
        return timezone.now().year

    @staticmethod
    def next_available_number(model, number_field, filters=None, start=1, exclude_pk=None):
        filters = filters or {}
        queryset = model.objects.filter(**filters)

        if exclude_pk:
            queryset = queryset.exclude(pk=exclude_pk)

        last_object = queryset.order_by(f"-{number_field}").first()

        if last_object:
            return (getattr(last_object, number_field) or 0) + 1

        return start

    @staticmethod
    def next_year_number(model, number_field, year_field, year=None, filters=None, start=1, exclude_pk=None):
        year = year or NumberingService.current_year()
        filters = filters or {}
        filters[year_field] = year

        return NumberingService.next_available_number(
            model=model,
            number_field=number_field,
            filters=filters,
            start=start,
            exclude_pk=exclude_pk,
        )

    @staticmethod
    def next_sequence(model, sequence_field, filters=None, start=1, exclude_pk=None):
        return NumberingService.next_available_number(
            model=model,
            number_field=sequence_field,
            filters=filters,
            start=start,
            exclude_pk=exclude_pk,
        )

    @staticmethod
    def dossier_number(number):
        return f"{number:04d}" if number else ""

    @staticmethod
    def intake_number(number, year):
        return f"З-{number:04d}/{year}" if number and year else ""

    @staticmethod
    def consultation_number(number, year, client_number=None):
        if not number or not year:
            return ""

        if client_number:
            return f"К-{client_number:04d}/{number:04d}/{year}"

        return f"К-{number:04d}/{year}"

    @staticmethod
    def service_number(number, year, client_number=None):
        if not number or not year:
            return ""

        if client_number:
            return f"П-{client_number:04d}/{number:04d}/{year}"

        return f"П-{number:04d}/{year}"

    @staticmethod
    def contract_number(client_number, year, contract_sequence=1):
        if not client_number or not year:
            return ""

        if contract_sequence and contract_sequence > 1:
            return f"{client_number:04d}/{contract_sequence}/{year}"

        return f"{client_number:04d}/{year}"

    @staticmethod
    def court_case_number(client_number, case_sequence=1):
        if not client_number:
            return ""

        return f"{client_number:04d}-{case_sequence or 1}"
