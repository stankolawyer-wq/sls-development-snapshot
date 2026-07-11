from pathlib import Path


class FolderService:
    @staticmethod
    def safe_code(code):
        return (code or "").replace("/", "-")

    @staticmethod
    def person_full_name(person):
        return f"{person.last_name} {person.first_name} {person.middle_name}".strip()

    @staticmethod
    def create_client_folder(client):
        from django.conf import settings

        dossier_code = FolderService.safe_code(client.dossier_number())
        client_name = FolderService.person_full_name(client) or "Без ПІБ"

        folder = settings.SLS_CLIENTS_ROOT / f"{dossier_code}_{client_name}"

        subfolders = [
            "Анкета",
            "Договір",
            "Документи клієнта",
            "Судові справи",
            "Фінанси",
            "Інше",
        ]

        folder.mkdir(parents=True, exist_ok=True)

        for subfolder in subfolders:
            (folder / subfolder).mkdir(exist_ok=True)

        return folder

    @staticmethod
    def create_contract_folder(contract):
        client_folder = Path(contract.client.folder_path)
        code = FolderService.safe_code(contract.contract_code())

        folder = client_folder / "Договір" / f"Договір {code}"
        folder.mkdir(parents=True, exist_ok=True)

        return folder

    @staticmethod
    def create_case_folder(case):
        code = FolderService.safe_code(case.case_code())

        if case.case_type == "service" and case.intake:
            base_folder = Path(case.intake.folder_path)

            folder = base_folder / "Судові справи" / f"Судова справа {code}"

        else:
            client_folder = Path(case.client.folder_path)

            folder = client_folder / "Судові справи" / f"Судова справа {code}"

        subfolders = [
            "01_Картка справи",
            "02_Заява",
            "03_Позов",
            "04_Відзив",
            "05_Докази",
            "06_Клопотання",
            "07_Судові рішення",
            "08_Виконавче провадження",
            "09_Листування",
            "10_Інше",
            "11_Апеляція",
            "12_Касація",
        ]

        folder.mkdir(parents=True, exist_ok=True)

        for subfolder in subfolders:
            (folder / subfolder).mkdir(exist_ok=True)

        return folder

    @staticmethod
    def intake_folder(intake):
        from django.conf import settings

        person_name = intake.person_full_name() or "Без ПІБ"
        code = FolderService.safe_code(intake.code())

        if intake.intake_type == "consultation":
            root = settings.SLS_CONSULTATIONS_ROOT
        elif intake.intake_type == "single_service":
            root = settings.SLS_SERVICES_ROOT
        else:
            root = settings.SLS_ROOT / "Звернення"

        folder = root / f"{code}_{person_name}"

        for subfolder in ["Анкета", "Надані документи", "Складений документ"]:
            (folder / subfolder).mkdir(parents=True, exist_ok=True)

        return folder
