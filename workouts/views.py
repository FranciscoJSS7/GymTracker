from decimal import Decimal

from django.contrib.auth.decorators import login_required
from django.db.models import Count, Max, Sum
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from .forms import MachineForm, RoutineForm, WorkoutSetForm
from .models import Machine, Routine, RoutineExercise, WorkoutSession, WorkoutSet


@login_required
def home(request):
    return today(request)


@login_required
def today(request):
    today_date = timezone.localdate()
    active_session = (
        WorkoutSession.objects
        .select_related('routine')
        .filter(user=request.user, date=today_date)
        .order_by('-started_at')
        .first()
    )
    routines = Routine.objects.filter(user=request.user).order_by('name')
    return render(
        request,
        'workouts/today.html',
        {
            'today': today_date,
            'active_session': active_session,
            'routines': routines,
            'active_nav': 'today',
        },
    )


@login_required
def start_workout(request, routine_id):
    routine = get_object_or_404(Routine, pk=routine_id, user=request.user)
    today_date = timezone.localdate()
    session = (
        WorkoutSession.objects
        .filter(user=request.user, routine=routine, date=today_date)
        .order_by('id')
        .first()
    )
    if session is None:
        session = WorkoutSession.objects.create(
            user=request.user,
            routine=routine,
            date=today_date,
        )
    return redirect('workout_detail', session_id=session.pk)


@login_required
def workout_detail(request, session_id):
    session = get_object_or_404(
        WorkoutSession.objects.select_related('routine'),
        pk=session_id,
        user=request.user,
    )
    routine_exercises = (
        RoutineExercise.objects
        .select_related('machine')
        .filter(routine=session.routine)
        .order_by('order', 'machine__name')
    )
    return render(
        request,
        'workouts/workout_detail.html',
        {
            'session': session,
            'routine_exercises': routine_exercises,
            'active_nav': 'today',
        },
    )


@login_required
def log_set(request, session_id, machine_id):
    session = get_object_or_404(
        WorkoutSession.objects.select_related('routine'),
        pk=session_id,
        user=request.user,
    )
    machine = get_object_or_404(Machine, pk=machine_id, user=request.user)

    if request.method == 'POST':
        form = WorkoutSetForm(request.POST)
        if form.is_valid():
            workout_set = form.save(commit=False)
            workout_set.session = session
            workout_set.machine = machine
            workout_set.save()
            return redirect('log_set', session_id=session.pk, machine_id=machine.pk)
    else:
        form = WorkoutSetForm()

    session_sets = (
        WorkoutSet.objects
        .filter(session=session, machine=machine)
        .order_by('-created_at')
    )
    stats = session_sets.aggregate(
        total_sets=Count('id'),
        total_reps=Sum('reps'),
        max_load=Max('load'),
    )
    previous_set = (
        WorkoutSet.objects
        .select_related('session')
        .filter(session__user=request.user, machine=machine)
        .exclude(session=session)
        .order_by('-created_at')
        .first()
    )
    last_reference_set = session_sets.first() or previous_set
    last_load = last_reference_set.load if last_reference_set else None
    step = get_load_step(machine)
    quick_loads = get_quick_loads(last_load, step)

    return render(
        request,
        'workouts/log_set.html',
        {
            'session': session,
            'machine': machine,
            'form': form,
            'session_sets': session_sets,
            'stats': stats,
            'previous_set': previous_set,
            'quick_loads': quick_loads,
            'active_nav': 'today',
        },
    )


@login_required
def machine_list(request):
    machines = Machine.objects.filter(user=request.user)
    return render(
        request,
        'workouts/machines/list.html',
        {'machines': machines, 'active_nav': 'machines'},
    )


@login_required
def machine_create(request):
    if request.method == 'POST':
        form = MachineForm(request.POST, request.FILES)
        if form.is_valid():
            machine = form.save(commit=False)
            machine.user = request.user
            machine.save()
            return redirect('machine_list')
    else:
        form = MachineForm()

    return render(
        request,
        'workouts/machines/form.html',
        {'form': form, 'active_nav': 'machines'},
    )


@login_required
def machine_detail(request, pk):
    machine = get_object_or_404(Machine, pk=pk, user=request.user)
    recent_sets = machine.workout_sets.select_related('session')[:10]
    return render(
        request,
        'workouts/machine_detail.html',
        {
            'machine': machine,
            'recent_sets': recent_sets,
            'active_nav': 'machines',
        },
    )


@login_required
def routine_list(request):
    routines = (
        Routine.objects
        .filter(user=request.user)
        .annotate(machine_count=Count('routine_exercises'))
        .order_by('name')
    )
    return render(
        request,
        'workouts/routines/list.html',
        {'routines': routines, 'active_nav': 'routines'},
    )


@login_required
def routine_create(request):
    if request.method == 'POST':
        form = RoutineForm(request.POST)
        if form.is_valid():
            routine = form.save(commit=False)
            routine.user = request.user
            routine.save()
            return redirect('routine_edit', routine_id=routine.pk)
    else:
        form = RoutineForm()

    return render(
        request,
        'workouts/routines/form.html',
        {'form': form, 'active_nav': 'routines'},
    )


@login_required
def routine_edit(request, routine_id):
    routine = get_object_or_404(Routine, pk=routine_id, user=request.user)
    machines = Machine.objects.filter(user=request.user).order_by('name')

    if request.method == 'POST':
        selected_ids = request.POST.getlist('machines')
        selected_ids = [int(machine_id) for machine_id in selected_ids]
        allowed_machines = {
            machine.pk: machine
            for machine in machines.filter(pk__in=selected_ids)
        }

        RoutineExercise.objects.filter(routine=routine).exclude(
            machine_id__in=allowed_machines.keys()
        ).delete()

        for index, machine_id in enumerate(selected_ids, start=1):
            machine = allowed_machines.get(machine_id)
            if machine is None:
                continue
            raw_order = request.POST.get(f'order_{machine_id}', '').strip()
            order = int(raw_order) if raw_order.isdigit() else index
            RoutineExercise.objects.update_or_create(
                routine=routine,
                machine=machine,
                defaults={'order': order},
            )
        return redirect('routine_list')

    existing = {
        item.machine_id: item
        for item in RoutineExercise.objects.filter(routine=routine)
    }
    machine_rows = [
        {
            'machine': machine,
            'checked': machine.pk in existing,
            'order': existing[machine.pk].order if machine.pk in existing else '',
        }
        for machine in machines
    ]
    return render(
        request,
        'workouts/routines/edit.html',
        {
            'routine': routine,
            'machine_rows': machine_rows,
            'active_nav': 'routines',
        },
    )


@login_required
def summary(request):
    today_date = timezone.localdate()
    month_start = today_date.replace(day=1)
    sessions = WorkoutSession.objects.filter(
        user=request.user,
        date__gte=month_start,
        date__lte=today_date,
    )
    sets = WorkoutSet.objects.filter(session__in=sessions)
    top_machines = (
        sets.values('machine__name')
        .annotate(total_sets=Count('id'), total_reps=Sum('reps'))
        .order_by('-total_sets', 'machine__name')[:5]
    )
    totals = sets.aggregate(total_sets=Count('id'), total_reps=Sum('reps'))
    return render(
        request,
        'workouts/summary.html',
        {
            'month_start': month_start,
            'today': today_date,
            'session_count': sessions.count(),
            'total_sets': totals['total_sets'] or 0,
            'total_reps': totals['total_reps'] or 0,
            'top_machines': top_machines,
            'active_nav': 'summary',
        },
    )


def get_load_step(machine):
    steps = {
        Machine.LoadType.KG: Decimal('2.5'),
        Machine.LoadType.LB: Decimal('5'),
        Machine.LoadType.PIN: Decimal('1'),
        Machine.LoadType.LEVEL: Decimal('1'),
    }
    return steps.get(machine.load_type, Decimal('1'))


def get_quick_loads(last_load, step):
    if last_load is None:
        return []
    lower = max(Decimal('0'), last_load - step)
    return [
        {'label': 'Bajar carga', 'value': lower},
        {'label': 'Repetir ultima', 'value': last_load},
        {'label': 'Subir carga', 'value': last_load + step},
    ]
