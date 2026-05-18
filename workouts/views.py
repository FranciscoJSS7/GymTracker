from decimal import Decimal
from datetime import timedelta

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Count, Max, Sum
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from .forms import BodyCheckInForm, MachineForm, RoutineForm, WorkoutSetForm
from .models import BodyCheckIn, Machine, Routine, RoutineExercise, WorkoutSession, WorkoutSet, format_decimal_for_display


@login_required
def home(request):
    return today(request)


@login_required
def today(request):
    today_date = timezone.localdate()
    active_session = (
        WorkoutSession.objects
        .select_related('routine')
        .filter(user=request.user, date=today_date, status=WorkoutSession.Status.ACTIVE)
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
        .filter(
            user=request.user,
            routine=routine,
            date=today_date,
            status=WorkoutSession.Status.ACTIVE,
        )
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
def cancel_today_workout(request):
    if request.method == 'POST':
        today_date = timezone.localdate()
        session = (
            WorkoutSession.objects
            .filter(
                user=request.user,
                date=today_date,
                status=WorkoutSession.Status.ACTIVE,
            )
            .order_by('-started_at')
            .first()
        )
        if session:
            session.delete()
            messages.success(request, 'Entrenamiento de hoy cancelado.')
        else:
            messages.info(request, 'No hay entrenamiento activo para cancelar.')
    return redirect('today')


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
            'today': timezone.localdate(),
            'active_nav': 'today',
        },
    )


@login_required
def finish_workout(request, session_id):
    session = get_object_or_404(
        WorkoutSession.objects.select_related('routine'),
        pk=session_id,
        user=request.user,
    )
    if request.method == 'POST':
        session.status = WorkoutSession.Status.COMPLETED
        session.finished_at = timezone.now()
        session.save(update_fields=['status', 'finished_at'])
    return redirect('workout_summary', session_id=session.pk)


@login_required
def workout_summary(request, session_id):
    session = get_object_or_404(
        WorkoutSession.objects.select_related('routine'),
        pk=session_id,
        user=request.user,
    )
    sets = (
        WorkoutSet.objects
        .select_related('machine')
        .filter(session=session)
        .order_by('created_at', 'id')
    )
    machine_ids = sets.values('machine_id').distinct().count()
    totals = sets.aggregate(total_reps=Sum('reps'))
    volume_total = sum((workout_set.load * workout_set.reps for workout_set in sets), Decimal('0'))
    machine_summaries = []
    for machine in Machine.objects.filter(workout_sets__session=session).distinct().order_by('name'):
        machine_sets = [workout_set for workout_set in sets if workout_set.machine_id == machine.pk]
        grouped_machine_sets = build_grouped_sets(machine_sets)
        max_load = max((workout_set.load for workout_set in machine_sets), default=None)
        machine_summaries.append({
            'machine': machine,
            'sets': grouped_machine_sets,
            'total_sets': len(grouped_machine_sets),
            'total_reps': sum(workout_set.reps for workout_set in machine_sets),
            'max_load': format_machine_load(machine, max_load) if max_load is not None else '-',
        })
    total_series = sum(item['total_sets'] for item in machine_summaries)
    previous_max_exists = has_new_max_load(session, sets)
    if previous_max_exists:
        message = 'Nuevo máximo registrado.'
    elif total_series >= 12:
        message = 'Buen entrenamiento, completaste buen volumen.'
    else:
        message = 'Entrenamiento corto, pero suma constancia.'

    return render(
        request,
        'workouts/workout_summary.html',
        {
            'session': session,
            'duration_label': format_duration(session.duration),
            'total_exercises': machine_ids,
            'total_sets': total_series,
            'total_reps': totals['total_reps'] or 0,
            'volume_total': format_decimal_for_display(volume_total),
            'machine_summaries': machine_summaries,
            'message': message,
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
            previous_best_load = get_previous_best_load(request.user, machine, session)
            previous_segment = (
                WorkoutSet.objects
                .filter(session=session, machine=machine)
                .order_by('-created_at', '-id')
                .first()
            )
            if request.POST.get('save_mode') == 'same_set' and previous_segment:
                workout_set.set_number = previous_segment.display_set_number
                workout_set.segment_order = previous_segment.segment_order + 1
            else:
                last_set_number = get_last_set_number(session, machine)
                workout_set.set_number = last_set_number + 1
                workout_set.segment_order = 1
            workout_set.save()
            feedback = [f'Serie guardada: {workout_set.formatted_result}']
            if workout_set.reps >= 12:
                feedback.append('Meta cumplida')
            if previous_best_load is None or workout_set.load > previous_best_load:
                feedback.append('Nuevo PR')
            messages.success(request, '. '.join(feedback) + '.')
            return redirect('log_set', session_id=session.pk, machine_id=machine.pk)
    else:
        form = WorkoutSetForm()

    session_sets = (
        WorkoutSet.objects
        .filter(session=session, machine=machine)
        .order_by('created_at', 'id')
    )
    stats = session_sets.aggregate(total_reps=Sum('reps'), max_load=Max('load'))
    grouped_sets = build_grouped_sets(session_sets)
    previous_best_load = get_previous_best_load(request.user, machine, session)
    for group in grouped_sets:
        group['is_pr'] = (
            previous_best_load is not None
            and any(segment.load > previous_best_load for segment in group['segments'])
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
    last_reference_set = session_sets.last() or previous_set
    last_load = last_reference_set.load if last_reference_set else None
    step = get_load_step(machine)
    quick_loads = get_quick_loads(last_load, step)
    exercise_volume = sum((workout_set.load * workout_set.reps for workout_set in session_sets), Decimal('0'))
    suggestion = get_next_set_suggestion(grouped_sets[-1], machine) if grouped_sets else None
    next_machine = get_next_machine(session, machine)

    return render(
        request,
        'workouts/log_set.html',
        {
            'session': session,
            'machine': machine,
            'form': form,
            'session_sets': session_sets,
            'grouped_sets': grouped_sets,
            'exercise_summary': {
                'total_sets': len(grouped_sets),
                'total_reps': stats['total_reps'] or 0,
                'max_load': format_machine_load(machine, stats['max_load']) if stats['max_load'] is not None else '-',
                'volume': format_volume(machine, exercise_volume),
            },
            'max_load_label': format_machine_load(machine, stats['max_load']) if stats['max_load'] is not None else '-',
            'previous_set': previous_set,
            'quick_loads': quick_loads,
            'suggestion': suggestion,
            'next_machine': next_machine,
            'active_nav': 'today',
        },
    )


@login_required
def workout_set_update(request, set_id):
    workout_set = get_object_or_404(
        WorkoutSet.objects.select_related('session', 'machine'),
        pk=set_id,
        session__user=request.user,
    )
    if request.method == 'POST':
        form = WorkoutSetForm(request.POST, instance=workout_set)
        if form.is_valid():
            form.save()
            messages.success(request, 'Serie actualizada.')
            return redirect(
                'log_set',
                session_id=workout_set.session_id,
                machine_id=workout_set.machine_id,
            )
    else:
        form = WorkoutSetForm(instance=workout_set)

    return render(
        request,
        'workouts/set_form.html',
        {
            'form': form,
            'workout_set': workout_set,
            'active_nav': 'today',
        },
    )


@login_required
def workout_set_delete(request, set_id):
    workout_set = get_object_or_404(
        WorkoutSet.objects.select_related('session', 'machine'),
        pk=set_id,
        session__user=request.user,
    )
    session_id = workout_set.session_id
    machine_id = workout_set.machine_id
    if request.method == 'POST':
        workout_set.delete()
        messages.success(request, 'Serie eliminada.')
    return redirect('log_set', session_id=session_id, machine_id=machine_id)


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
def machine_update(request, pk):
    machine = get_object_or_404(Machine, pk=pk, user=request.user)
    if request.method == 'POST':
        form = MachineForm(request.POST, request.FILES, instance=machine)
        if form.is_valid():
            form.save()
            return redirect('machine_detail', pk=machine.pk)
    else:
        form = MachineForm(instance=machine)

    return render(
        request,
        'workouts/machines/form.html',
        {
            'form': form,
            'machine': machine,
            'is_edit': True,
            'active_nav': 'machines',
        },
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
def routine_update(request, routine_id):
    routine = get_object_or_404(Routine, pk=routine_id, user=request.user)
    if request.method == 'POST':
        form = RoutineForm(request.POST, instance=routine)
        if form.is_valid():
            form.save()
            return redirect('routine_list')
    else:
        form = RoutineForm(instance=routine)

    return render(
        request,
        'workouts/routines/form.html',
        {
            'form': form,
            'routine': routine,
            'is_edit': True,
            'active_nav': 'routines',
        },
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


@login_required
def checkin(request):
    today_date = timezone.localdate()
    checkin_obj = BodyCheckIn.objects.filter(user=request.user, date=today_date).first()
    trained_today = WorkoutSession.objects.filter(user=request.user, date=today_date).exists()

    if request.method == 'POST':
        form = BodyCheckInForm(request.POST, instance=checkin_obj)
        if form.is_valid():
            body_checkin = form.save(commit=False)
            body_checkin.user = request.user
            body_checkin.date = today_date
            body_checkin.save()
            messages.success(request, 'Check-in guardado.')
            return redirect('progress')
    else:
        form = BodyCheckInForm(instance=checkin_obj)

    return render(
        request,
        'workouts/checkin.html',
        {
            'form': form,
            'today': today_date,
            'checkin': checkin_obj,
            'trained_today': trained_today,
            'active_nav': 'checkin',
        },
    )


@login_required
def checkin_edit(request, date):
    checkin_obj = get_object_or_404(BodyCheckIn, user=request.user, date=date)
    if request.method == 'POST':
        form = BodyCheckInForm(request.POST, instance=checkin_obj)
        if form.is_valid():
            form.save()
            messages.success(request, 'Check-in actualizado.')
            return redirect('weight_history')
    else:
        form = BodyCheckInForm(instance=checkin_obj)

    trained_that_day = WorkoutSession.objects.filter(user=request.user, date=date).exists()
    return render(
        request,
        'workouts/checkin.html',
        {
            'form': form,
            'today': date,
            'checkin': checkin_obj,
            'trained_today': trained_that_day,
            'is_edit': True,
            'active_nav': 'checkin',
        },
    )


@login_required
def progress(request):
    today_date = timezone.localdate()
    week_start = today_date - timedelta(days=today_date.weekday())
    month_start = today_date.replace(day=1)

    checkins = BodyCheckIn.objects.filter(user=request.user).order_by('date')
    first_checkin = checkins.first()
    latest_checkin = checkins.last()
    month_checkins = checkins.filter(date__gte=month_start, date__lte=today_date)

    current_weight = latest_checkin.body_weight_kg if latest_checkin else None
    weight_change = None
    if first_checkin and latest_checkin:
        weight_change = latest_checkin.body_weight_kg - first_checkin.body_weight_kg

    month_sessions = WorkoutSession.objects.filter(
        user=request.user,
        date__gte=month_start,
        date__lte=today_date,
    )
    week_sessions = WorkoutSession.objects.filter(
        user=request.user,
        date__gte=week_start,
        date__lte=today_date,
    )
    month_sets = WorkoutSet.objects.filter(session__in=month_sessions)
    set_totals = month_sets.aggregate(total_sets=Count('id'), total_reps=Sum('reps'))
    week_session_count = week_sessions.count()
    adherence_week = min(100, round((week_session_count / 3) * 100))

    top_machines = (
        month_sets.values('machine__name')
        .annotate(total_sets=Count('id'), total_reps=Sum('reps'))
        .order_by('-total_sets', 'machine__name')[:5]
    )
    best_loads = (
        month_sets
        .values('machine__name')
        .annotate(best_load=Max('load'))
        .order_by('machine__name')
    )

    progress_message = get_progress_message(first_checkin, latest_checkin, week_session_count)

    return render(
        request,
        'workouts/progress.html',
        {
            'today': today_date,
            'month_start': month_start,
            'week_start': week_start,
            'current_weight': current_weight,
            'weight_change': weight_change,
            'has_weight_change': weight_change is not None,
            'month_workouts': month_sessions.count(),
            'week_workouts': week_session_count,
            'month_sets': set_totals['total_sets'] or 0,
            'month_reps': set_totals['total_reps'] or 0,
            'creatine_days_month': month_checkins.filter(took_creatine=True).count(),
            'adherence_week': adherence_week,
            'top_machines': top_machines,
            'best_loads': best_loads,
            'progress_message': progress_message,
            'active_nav': 'progress',
        },
    )


@login_required
def weight_history(request):
    checkins = BodyCheckIn.objects.filter(user=request.user).order_by('-date')
    rows = []
    previous = None
    for item in reversed(list(checkins)):
        difference = None
        if previous:
            difference = item.body_weight_kg - previous.body_weight_kg
        rows.append({'checkin': item, 'difference': difference})
        previous = item
    rows.reverse()

    return render(
        request,
        'workouts/weight_history.html',
        {
            'rows': rows,
            'active_nav': 'progress',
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
        {'label': 'Bajar carga', 'value': format_decimal_input(lower)},
        {'label': 'Repetir ultima', 'value': format_decimal_input(last_load)},
        {'label': 'Subir carga', 'value': format_decimal_input(last_load + step)},
    ]


def format_decimal_input(value):
    normalized = value.quantize(Decimal('0.01')).normalize()
    return format(normalized, 'f')


def format_machine_load(machine, load):
    if load is None:
        return '-'
    value = format_decimal_for_display(load)
    if machine.load_type == Machine.LoadType.PIN:
        return f'pin {value}'
    if machine.load_type == Machine.LoadType.LEVEL:
        return f'nivel {value}'
    return f'{value} {machine.load_unit_label}'


def format_volume(machine, volume):
    value = format_decimal_for_display(volume)
    if machine.load_type == Machine.LoadType.LB:
        kg_value = format_decimal_for_display(volume * Decimal('0.45359237'))
        return f'{value} lb ({kg_value} kg)'
    if machine.load_type == Machine.LoadType.PIN:
        return f'pin {value}'
    if machine.load_type == Machine.LoadType.LEVEL:
        return f'nivel {value}'
    return f'{value} {machine.load_unit_label}'


def get_previous_best_load(user, machine, session):
    return (
        WorkoutSet.objects
        .filter(session__user=user, machine=machine)
        .exclude(session=session)
        .aggregate(max_load=Max('load'))['max_load']
    )


def get_next_machine(session, current_machine):
    if not session.routine:
        return None
    ordered_items = list(
        RoutineExercise.objects
        .select_related('machine')
        .filter(routine=session.routine)
        .order_by('order', 'machine__name')
    )
    for index, item in enumerate(ordered_items):
        if item.machine_id == current_machine.pk and index + 1 < len(ordered_items):
            return ordered_items[index + 1].machine
    return None


def get_next_set_suggestion(group, machine):
    total_reps = group['total_reps']
    last_segment = group['segments'][-1]
    load = last_segment.formatted_load
    if total_reps >= 12:
        return f'Sugerencia: mantén o sube desde {load}.'
    if total_reps >= 8:
        return f'Sugerencia: repite {load} e intenta llegar a 12 reps.'
    return f'Sugerencia: baja carga desde {load} para acercarte a 12 reps.'


def get_last_set_number(session, machine):
    existing_numbers = [
        workout_set.display_set_number
        for workout_set in WorkoutSet.objects.filter(session=session, machine=machine)
    ]
    return max(existing_numbers, default=0)


def build_grouped_sets(sets):
    groups = []
    group_index = {}
    fallback_number = 0
    for workout_set in sets:
        set_number = workout_set.set_number
        if set_number is None:
            fallback_number += 1
            set_number = fallback_number
        key = set_number
        if key not in group_index:
            group_index[key] = {
                'number': set_number,
                'segments': [],
                'total_reps': 0,
                'latest_time': workout_set.created_at,
            }
            groups.append(group_index[key])
        group = group_index[key]
        group['segments'].append(workout_set)
        group['total_reps'] += workout_set.reps
        group['latest_time'] = workout_set.created_at
    for group in groups:
        group['target_met'] = group['total_reps'] >= 12
        group['feedback'] = 'OK' if group['target_met'] else f'Faltaron {12 - group["total_reps"]}'
    return groups


def format_duration(duration):
    if not duration:
        return '-'
    total_minutes = max(1, round(duration.total_seconds() / 60))
    hours, minutes = divmod(total_minutes, 60)
    if hours:
        return f'{hours} h {minutes} min'
    return f'{minutes} min'


def has_new_max_load(session, sets):
    for workout_set in sets:
        previous_max = (
            WorkoutSet.objects
            .filter(
                session__user=session.user,
                machine=workout_set.machine,
                created_at__lt=workout_set.created_at,
            )
            .exclude(session=session)
            .aggregate(max_load=Max('load'))['max_load']
        )
        if previous_max is not None and workout_set.load > previous_max:
            return True
    return False


def get_progress_message(first_checkin, latest_checkin, week_session_count):
    if not first_checkin or not latest_checkin:
        return 'Registra tu primer peso para empezar a medir progreso.'
    if week_session_count >= 3:
        return 'Cumpliste la meta semanal.'
    if latest_checkin.body_weight_kg > first_checkin.body_weight_kg:
        return 'Vas subiendo, buen progreso.'
    if latest_checkin.body_weight_kg < first_checkin.body_weight_kg:
        return 'Estas bajando, revisa comida y constancia.'
    return 'Aun puedes completar tu meta semanal.'
