from django.db import migrations

# Fanny Guerrero Maya (Experta Comisionada, CREG) speaks on Thursday at 11:00,
# online. To make room without touching lunch:
# - Thursday: INI moves up to 10:35, Daniel Herrera goes right after her (11:35)
#   and lunch starts at 11:55.
# - Luis Eduardo Jaimes' talk moves to Friday 10:25; Darío Cruz, Panel 2 and the
#   closing run 35 min later (the day ends at 13:10).
NINO = (
    ' | Relación del fenómeno del Niño y la energía nuclear en la seguridad energética'
    ' de Colombia | Luis Eduardo Jaimes, Vicepresidente Junta Directiva AsNC'
)
INI = ' | Instrumentación Nuclear | Mauricio Peñaloza, Gerente INI | Aliado'
DANIEL = (
    ' | El Nuevo Mapa de la Nucleoelectricidad en el Siglo XXI'
    ' | Daniel Herrera, Director de Relaciones Estratégicas, AsNC, virtual'
)
FANNY = (
    '11:00 – 11:35 | La visión de la CREG frente a la llegada de la nucleoelectricidad a Colombia'
    ' | Fanny Guerrero Maya, Experta Comisionada de la CREG, virtual'
)
DARIO = ' | Fusión nuclear | Darío Cruz, Executive Officer de Fusenet, virtual'
PANEL_2 = (
    ' | Panel 2. Educación y construcción de capacidades para el entorno nuclear colombiano'
    ' | Adriana Rincón y Lourdes Meriño (Docente e investigadora Universidad del Atlántico),'
    ' Darío Cruz (Executive Officer de Fusenet, virtual), Christian Moreno (Docente e'
    ' investigador Universitario CUC) y Carlos Cárdenas (Presidente Nacional de ACIEM)'
)

# (old line, new lines). An empty tuple removes the line.
FORWARD = [
    ('10:35 – 11:10' + NINO, ('10:35 – 10:55' + INI,)),
    ('11:10 – 11:30' + INI, (FANNY,)),
    ('11:30 – 11:50' + DANIEL, ('11:35 – 11:55' + DANIEL,)),
    ('11:50 – 13:30 | Almuerzo |', ('11:55 – 13:30 | Almuerzo |',)),
    ('10:25 – 11:00' + DARIO, ('10:25 – 11:00' + NINO, '11:00 – 11:35' + DARIO)),
    ('11:00 – 12:20' + PANEL_2, ('11:35 – 12:55' + PANEL_2,)),
    ('12:20 – 12:35 | Clausura |', ('12:55 – 13:10 | Clausura |',)),
]
BEFORE = [old for old, _ in FORWARD]
AFTER = [line for _, new in FORWARD for line in new]


def rewrite(apps, expected, changes):
    """Swap whole lines, only when the agenda is still as we left it."""
    Simposio = apps.get_model('simposio', 'Simposio')
    for simposio in Simposio.objects.all():
        lines = [line.strip() for line in simposio.agenda.replace('\r\n', '\n').split('\n')]
        if not all(line in lines for line in expected):
            continue
        result = []
        for line in lines:
            result.extend(changes.get(line, (line,)))
        simposio.agenda = '\n'.join(result)
        simposio.save(update_fields=['agenda'])


def update(apps, schema_editor):
    rewrite(apps, BEFORE, dict(FORWARD))


def revert(apps, schema_editor):
    # Each old line comes back in the place of the first new line that replaced it.
    changes = {}
    for old, new in FORWARD:
        changes[new[0]] = (old,)
        for extra in new[1:]:
            changes[extra] = ()
    # The Friday pair (Niño + Darío) becomes Darío alone again; Niño returns to Thursday.
    changes['10:25 – 11:00' + NINO] = ('10:25 – 11:00' + DARIO,)
    changes['11:00 – 11:35' + DARIO] = ()
    changes['10:35 – 10:55' + INI] = ('10:35 – 11:10' + NINO,)
    changes[FANNY] = ('11:10 – 11:30' + INI,)
    rewrite(apps, AFTER, changes)


class Migration(migrations.Migration):

    dependencies = [
        ('simposio', '0035_confirmacion_de_asistencia'),
    ]

    operations = [
        migrations.RunPython(update, revert),
    ]
