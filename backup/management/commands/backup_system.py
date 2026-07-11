import shutil
from pathlib import Path
from datetime import datetime
from django.conf import settings
from django.core.management.base import BaseCommand


class Command(BaseCommand):
    help = "Create full backup of Stanko Legal System"

    def handle(self, *args, **options):
        project_root = settings.BASE_DIR
        main_root = project_root.parent
        backup_root = main_root / "Backups"
        timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M")
        backup_dir = backup_root / f"SLS_backup_{timestamp}"
        backup_dir.mkdir(parents=True, exist_ok=True)

        self.copy_file(project_root / "db.sqlite3", backup_dir / "database" / "db.sqlite3")
        self.copy_folder(settings.SLS_CLIENTS_ROOT, backup_dir / "Клієнти")
        self.copy_folder(settings.SLS_CONSULTATIONS_ROOT, backup_dir / "Консультації")
        self.copy_folder(settings.SLS_SERVICES_ROOT, backup_dir / "Послуги")
        self.copy_folder(project_root / "media", backup_dir / "media")
        self.copy_folder(settings.DOCUMENT_TEMPLATES_ROOT, backup_dir / "document_templates")
        self.copy_file(project_root / "crm_lawfirm" / "settings.py", backup_dir / "settings" / "settings.py")
        self.copy_file(project_root / "requirements.txt", backup_dir / "settings" / "requirements.txt")

        (backup_dir / "version.txt").write_text(
            "Stanko Legal System\nVersion: SLS v1.0 test\nBackup created: " + timestamp + "\n",
            encoding="utf-8"
        )
        self.stdout.write(self.style.SUCCESS(f"Резервну копію створено: {backup_dir}"))

    def copy_file(self, source, destination):
        source = Path(source)
        destination = Path(destination)
        if source.exists():
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source, destination)

    def copy_folder(self, source, destination):
        source = Path(source)
        destination = Path(destination)
        if source.exists():
            shutil.copytree(source, destination, dirs_exist_ok=True)
