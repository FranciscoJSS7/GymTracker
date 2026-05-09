from decimal import Decimal

from django.conf import settings
from django.db import models
from django.urls import reverse


class Machine(models.Model):
    class LoadType(models.TextChoices):
        KG = 'kg', 'Kilogramos'
        LB = 'lb', 'Libras'
        PIN = 'pin', 'Barra / pin'
        LEVEL = 'level', 'Nivel'

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='machines',
    )
    name = models.CharField('nombre', max_length=120)
    photo = models.ImageField('foto', upload_to='machines/', blank=True)
    load_type = models.CharField(
        'tipo de carga',
        max_length=12,
        choices=LoadType.choices,
        default=LoadType.KG,
    )
    created_at = models.DateTimeField('creada', auto_now_add=True)
    updated_at = models.DateTimeField('actualizada', auto_now=True)

    class Meta:
        ordering = ['name']
        constraints = [
            models.UniqueConstraint(
                fields=['user', 'name'],
                name='unique_machine_name_per_user',
            ),
        ]
        verbose_name = 'maquina / ejercicio'
        verbose_name_plural = 'maquinas / ejercicios'

    def __str__(self):
        return self.name

    def get_absolute_url(self):
        return reverse('machine_detail', kwargs={'pk': self.pk})

    @property
    def load_unit_label(self):
        labels = {
            self.LoadType.KG: 'kg',
            self.LoadType.LB: 'lb',
            self.LoadType.PIN: 'pin',
            self.LoadType.LEVEL: 'nivel',
        }
        return labels.get(self.load_type, self.load_type)


class Routine(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='routines',
    )
    name = models.CharField('nombre', max_length=120)
    description = models.TextField('descripcion', blank=True)
    machines = models.ManyToManyField(
        Machine,
        through='RoutineExercise',
        related_name='routines',
        blank=True,
    )
    created_at = models.DateTimeField('creada', auto_now_add=True)

    class Meta:
        ordering = ['name']
        constraints = [
            models.UniqueConstraint(
                fields=['user', 'name'],
                name='unique_routine_name_per_user',
            ),
        ]
        verbose_name = 'rutina'
        verbose_name_plural = 'rutinas'

    def __str__(self):
        return self.name


class RoutineExercise(models.Model):
    routine = models.ForeignKey(
        Routine,
        on_delete=models.CASCADE,
        related_name='routine_exercises',
    )
    machine = models.ForeignKey(
        Machine,
        on_delete=models.CASCADE,
        related_name='routine_exercises',
    )
    order = models.PositiveSmallIntegerField('orden', default=0)
    notes = models.CharField('notas', max_length=200, blank=True)

    class Meta:
        ordering = ['order', 'machine__name']
        constraints = [
            models.UniqueConstraint(
                fields=['routine', 'machine'],
                name='unique_machine_per_routine',
            ),
        ]
        verbose_name = 'ejercicio de rutina'
        verbose_name_plural = 'ejercicios de rutina'

    def __str__(self):
        return f'{self.routine} - {self.machine}'


class WorkoutSession(models.Model):
    class Status(models.TextChoices):
        ACTIVE = 'active', 'Activa'
        COMPLETED = 'completed', 'Finalizada'

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='workout_sessions',
    )
    routine = models.ForeignKey(
        Routine,
        on_delete=models.SET_NULL,
        related_name='workout_sessions',
        null=True,
        blank=True,
    )
    date = models.DateField('fecha')
    status = models.CharField(
        'estado',
        max_length=16,
        choices=Status.choices,
        default=Status.ACTIVE,
    )
    started_at = models.DateTimeField('inicio', auto_now_add=True)
    finished_at = models.DateTimeField('termino', null=True, blank=True)

    class Meta:
        ordering = ['-date', '-started_at']
        verbose_name = 'entrenamiento'
        verbose_name_plural = 'entrenamientos'

    def __str__(self):
        routine = self.routine.name if self.routine else 'Sin rutina'
        return f'{self.user} - {routine} - {self.date}'

    @property
    def duration(self):
        if not self.finished_at:
            return None
        return self.finished_at - self.started_at


class WorkoutSet(models.Model):
    session = models.ForeignKey(
        WorkoutSession,
        on_delete=models.CASCADE,
        related_name='sets',
    )
    machine = models.ForeignKey(
        Machine,
        on_delete=models.PROTECT,
        related_name='workout_sets',
    )
    load = models.DecimalField('carga', max_digits=7, decimal_places=2)
    reps = models.PositiveSmallIntegerField('repeticiones')
    set_number = models.PositiveSmallIntegerField('numero de serie', null=True, blank=True)
    segment_order = models.PositiveSmallIntegerField('orden dentro de la serie', default=1)
    created_at = models.DateTimeField('registrada', auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'serie'
        verbose_name_plural = 'series'

    def __str__(self):
        return f'{self.machine} - {self.load} x {self.reps}'

    @property
    def formatted_load(self):
        load = format_decimal_for_display(self.load)
        kg_equivalent = self.load * Decimal('0.45359237')
        if self.machine.load_type == Machine.LoadType.PIN:
            return f'pin {load}'
        if self.machine.load_type == Machine.LoadType.LEVEL:
            return f'nivel {load}'
        if self.machine.load_type == Machine.LoadType.LB:
            return f'{load} lb ({format_decimal_for_display(kg_equivalent)} kg)'
        return f'{load} {self.machine.load_unit_label}'

    @property
    def formatted_result(self):
        return f'{self.formatted_load} x {self.reps}'

    @property
    def reps_target_met(self):
        return self.reps >= 12

    @property
    def reps_missing(self):
        return max(0, 12 - self.reps)

    @property
    def reps_feedback_label(self):
        if self.reps_target_met:
            return 'OK'
        return f'Faltaron {self.reps_missing}'

    @property
    def display_set_number(self):
        return self.set_number or self.pk


class BodyCheckIn(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='body_checkins',
    )
    date = models.DateField('fecha')
    body_weight_kg = models.DecimalField('peso corporal kg', max_digits=5, decimal_places=2)
    took_creatine = models.BooleanField('tomo creatina', default=False)
    notes = models.TextField('notas', blank=True)
    created_at = models.DateTimeField('creado', auto_now_add=True)
    updated_at = models.DateTimeField('actualizado', auto_now=True)

    class Meta:
        ordering = ['-date']
        constraints = [
            models.UniqueConstraint(
                fields=['user', 'date'],
                name='unique_body_checkin_per_user_date',
            ),
        ]
        verbose_name = 'check-in fisico'
        verbose_name_plural = 'check-ins fisicos'

    def __str__(self):
        return f'{self.user} - {self.date} - {self.body_weight_kg} kg'


def format_decimal_for_display(value):
    normalized = value.quantize(Decimal('0.01')).normalize()
    text = format(normalized, 'f')
    return text.replace('.', ',')
