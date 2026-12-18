from django.db import migrations
from django.core.validators import validate_email
from django.core.exceptions import ValidationError


def migrate_staff_data(apps, schema_editor):
    Tasked_to = apps.get_model("lddt_app", "Tasked_to")
    AccessStatement = apps.get_model("lddt_app", "AccessStatement")

    db_alias = schema_editor.connection.alias

    staff = Tasked_to.objects.using(db_alias)
    statements = AccessStatement.objects.using(db_alias)

    emails_migrated = 0
    assignments_cleared = 0
    placeholder_records_removed = 0

    print("\nStarting accessibility staff data migration...")

    # 1. Copy existing email addresses into the new email field.
    for person in staff.all().iterator():
        name = person.name.strip()

        if name.lower() == "unassigned":
            continue

        if not person.email:
            try:
                validate_email(name)
            except ValidationError:
                print(f"REVIEW REQUIRED: Staff record ID {person.pk}")
                continue

            person.email = name
            person.save(
                using=db_alias,
                update_fields=["email"]
            )

            emails_migrated += 1

    # 2. Find special Unassigned records.
    unassigned_records = [
        person.pk
        for person in staff.all()
        if person.name.strip().lower() == "unassigned"
    ]

    # 3. Convert placeholder assignments to NULL.
    if unassigned_records:
        assignments_cleared = statements.filter(
            wa_statement_tasked_to_last_id__in=unassigned_records
        ).update(
            wa_statement_tasked_to_last=None,
            assigned_at=None
        )

        # 4. Remove the special Unassigned records.
        placeholder_records_removed = staff.filter(
            pk__in=unassigned_records
        ).count()

        staff.filter(
            pk__in=unassigned_records
        ).delete()

    # 5. Display migration summary.
    print("\nAccessibility staff migration completed.")
    print(f"Email addresses migrated: {emails_migrated}")
    print(f"Placeholder assignments cleared: {assignments_cleared}")
    print(f"Placeholder records removed: {placeholder_records_removed}")
    print(f"Remaining staff records: {staff.count()}")
    print(f"Total accessibility records: {statements.count()}")


class Migration(migrations.Migration):

    dependencies = [
        (
            "lddt_app",
            "0067_alter_tasked_to_options_accessstatement_assigned_at_and_more"
        ),
    ]

    operations = [
        migrations.RunPython(migrate_staff_data),
    ]