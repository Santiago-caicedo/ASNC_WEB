from django.db import migrations

# The closing on Friday includes the signing of the Declaración de Barranquilla.
CHANGES = (
    (
        '12:55 – 13:10 | Clausura |',
        '12:55 – 13:10 | Clausura y firma de la Declaración de Barranquilla |',
    ),
)


def replace_in_agenda(apps, changes):
    Simposio = apps.get_model('simposio', 'Simposio')
    for simposio in Simposio.objects.all():
        agenda = simposio.agenda
        for old, new in changes:
            if new not in agenda:
                agenda = agenda.replace(old, new)
        if agenda != simposio.agenda:
            simposio.agenda = agenda
            simposio.save(update_fields=['agenda'])


def update(apps, schema_editor):
    replace_in_agenda(apps, CHANGES)


def revert(apps, schema_editor):
    replace_in_agenda(apps, [(new, old) for old, new in CHANGES])


class Migration(migrations.Migration):

    dependencies = [
        ('simposio', '0037_juan_pablo_parra_panel_1'),
    ]

    operations = [
        migrations.RunPython(update, revert),
    ]
