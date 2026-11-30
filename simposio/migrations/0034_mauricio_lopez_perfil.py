from django.db import migrations

# Mauricio López's profile (Perfil ML2026.docx): his title at the SGC and the
# title of his Friday 8:55 talk.
CHANGES = (
    (
        '| IAN-R1: el reactor que puede formar a la nueva generación nuclear de Colombia'
        ' | Mauricio López, Coordinador del reactor IAN-R1, Servicio Geológico Colombiano',
        '| Impacto del Reactor Nuclear de Investigación en la construcción del camino de la'
        ' nucleoelectricidad | Mauricio López, Coordinador del Grupo de Trabajo Reactor Nuclear,'
        ' Servicio Geológico Colombiano',
    ),
)


def replace_in_agenda(apps, changes):
    Simposio = apps.get_model('simposio', 'Simposio')
    for simposio in Simposio.objects.all():
        agenda = simposio.agenda
        for old, new in changes:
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
        ('simposio', '0033_cargos_win_uatlantico_y_herling_gonzalez'),
    ]

    operations = [
        migrations.RunPython(update, revert),
    ]
