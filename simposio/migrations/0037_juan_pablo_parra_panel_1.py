from django.db import migrations

# Juan Pablo Parra (Ministerio de Minas y Energía) takes the open seat of
# Thursday's Panel 1.
CHANGES = (
    (
        '), Diana Montaña (UPME) y Por confirmar; Modera:',
        '), Diana Montaña (UPME) y Juan Pablo Parra (Coordinador de Asuntos Nucleares'
        ' del Ministerio de Minas y Energía); Modera:',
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
        ('simposio', '0036_fanny_guerrero_creg'),
    ]

    operations = [
        migrations.RunPython(update, revert),
    ]
