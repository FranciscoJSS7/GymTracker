# Generated manually for the BodyCheckIn progress module.

import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
        ('workouts', '0001_initial'),
    ]

    operations = [
        migrations.CreateModel(
            name='BodyCheckIn',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('date', models.DateField(verbose_name='fecha')),
                ('body_weight_kg', models.DecimalField(decimal_places=2, max_digits=5, verbose_name='peso corporal kg')),
                ('took_creatine', models.BooleanField(default=False, verbose_name='tomo creatina')),
                ('notes', models.TextField(blank=True, verbose_name='notas')),
                ('created_at', models.DateTimeField(auto_now_add=True, verbose_name='creado')),
                ('updated_at', models.DateTimeField(auto_now=True, verbose_name='actualizado')),
                ('user', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='body_checkins', to=settings.AUTH_USER_MODEL)),
            ],
            options={
                'verbose_name': 'check-in fisico',
                'verbose_name_plural': 'check-ins fisicos',
                'ordering': ['-date'],
            },
        ),
        migrations.AddConstraint(
            model_name='bodycheckin',
            constraint=models.UniqueConstraint(fields=('user', 'date'), name='unique_body_checkin_per_user_date'),
        ),
    ]
