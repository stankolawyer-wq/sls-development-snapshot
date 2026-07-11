# Changelog — SLS Service Cover

## Added
- `generate_intake_cover(intake, request=None)` in `document_generation/services.py`.
- Admin URL `intake-cover`.
- Button `🗂 Обкладинка` for `single_service` intake cards.

## Changed
- `intakes/admin.py` now imports `generate_intake_cover`.

## Database
- No model changes.
- No migrations.
