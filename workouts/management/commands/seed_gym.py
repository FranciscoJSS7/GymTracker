from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from workouts.models import Machine, Routine, RoutineExercise, WorkoutSession, WorkoutSet


class Command(BaseCommand):
    help = 'Crea datos demo para probar el flujo de gimnasio.'

    @transaction.atomic
    def handle(self, *args, **options):
        user = self.get_or_create_demo_user()

        machines = self.create_machines(user)
        routines = self.create_routines(user)
        self.create_routine_exercises(routines, machines)
        session = self.create_demo_session(user, routines['Pecho y tríceps'])
        demo_sets = self.create_demo_sets(session, machines)

        self.stdout.write(self.style.SUCCESS('Datos demo creados correctamente'))
        self.stdout.write(f'Usuario usado: {user.username}')
        self.stdout.write(f'Cantidad de máquinas: {len(machines)}')
        self.stdout.write(f'Cantidad de rutinas: {len(routines)}')
        self.stdout.write(f'Cantidad de series: {len(demo_sets)}')

    def get_or_create_demo_user(self):
        User = get_user_model()
        user = User.objects.filter(is_superuser=True).order_by('id').first()
        if user:
            return user

        user, created = User.objects.get_or_create(
            username='fran',
            defaults={
                'email': 'fran@example.com',
                'is_staff': True,
                'is_superuser': True,
            },
        )
        if created:
            user.set_password('admin12345')
            user.save(update_fields=['password'])
        else:
            user.email = user.email or 'fran@example.com'
            user.is_staff = True
            user.is_superuser = True
            user.save(update_fields=['email', 'is_staff', 'is_superuser'])
        return user

    def create_machines(self, user):
        machine_data = [
            ('Press pecho máquina', Machine.LoadType.LB),
            ('Jalón al pecho', Machine.LoadType.KG),
            ('Prensa piernas', Machine.LoadType.KG),
            ('Curl bíceps máquina', Machine.LoadType.KG),
            ('Extensión tríceps polea', Machine.LoadType.KG),
        ]

        machines = {}
        for name, load_type in machine_data:
            machine, _ = Machine.objects.update_or_create(
                user=user,
                name=name,
                defaults={'load_type': load_type},
            )
            machines[name] = machine
        return machines

    def create_routines(self, user):
        routine_names = [
            'Pecho y tríceps',
            'Espalda y bíceps',
            'Piernas',
        ]

        routines = {}
        for name in routine_names:
            routine, _ = Routine.objects.get_or_create(
                user=user,
                name=name,
                defaults={'description': ''},
            )
            routines[name] = routine
        return routines

    def create_routine_exercises(self, routines, machines):
        routine_exercises = {
            'Pecho y tríceps': [
                ('Press pecho máquina', 1),
                ('Extensión tríceps polea', 2),
            ],
            'Espalda y bíceps': [
                ('Jalón al pecho', 1),
                ('Curl bíceps máquina', 2),
            ],
            'Piernas': [
                ('Prensa piernas', 1),
            ],
        }

        for routine_name, exercises in routine_exercises.items():
            for machine_name, order in exercises:
                RoutineExercise.objects.update_or_create(
                    routine=routines[routine_name],
                    machine=machines[machine_name],
                    defaults={'order': order},
                )

    def create_demo_session(self, user, routine):
        session = WorkoutSession.objects.filter(
            user=user,
            routine=routine,
            date=timezone.localdate(),
        ).order_by('id').first()
        if session is None:
            session = WorkoutSession.objects.create(
                user=user,
                routine=routine,
                date=timezone.localdate(),
            )
        return session

    def create_demo_sets(self, session, machines):
        set_data = [
            ('Press pecho máquina', Decimal('40'), 12),
            ('Press pecho máquina', Decimal('45'), 10),
            ('Extensión tríceps polea', Decimal('25'), 12),
        ]

        demo_sets = []
        for machine_name, load, reps in set_data:
            workout_set, _ = WorkoutSet.objects.get_or_create(
                session=session,
                machine=machines[machine_name],
                load=load,
                reps=reps,
            )
            demo_sets.append(workout_set)
        return demo_sets
