
from django.conf import settings
from django.db import migrations

def create_missing_profiles(apps, schema_editor):
    Profile = apps.get_model("games", "Profile")

    user_app_label, user_model_name = settings.AUTH_USER_MODEL.split(".")
    User = apps.get_model(user_app_label, user_model_name)

    db_alias = schema_editor.connection.alias

    users = User.objects.using(db_alias).iterator()

    profiles = [
        Profile(user_id=user.pk)
        for user in users
    ]

    Profile.objects.using(db_alias).bulk_create(
        profiles,
        batch_size=500,
        ignore_conflicts=True
    )

class Migration(migrations.Migration):

    dependencies = [
        ("games", "0005_profile"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.RunPython(
            create_missing_profiles,
            migrations.RunPython.noop
        ),
    ]