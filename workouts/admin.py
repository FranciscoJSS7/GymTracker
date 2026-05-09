from django.contrib import admin

from .models import BodyCheckIn, Machine, Routine, RoutineExercise, WorkoutSession, WorkoutSet


@admin.register(Machine)
class MachineAdmin(admin.ModelAdmin):
    list_display = ('name', 'user', 'load_type', 'created_at')
    list_filter = ('load_type', 'created_at')
    search_fields = ('name', 'user__username')


class RoutineExerciseInline(admin.TabularInline):
    model = RoutineExercise
    extra = 1
    autocomplete_fields = ('machine',)


@admin.register(Routine)
class RoutineAdmin(admin.ModelAdmin):
    list_display = ('name', 'user', 'created_at')
    search_fields = ('name', 'user__username')
    inlines = (RoutineExerciseInline,)


@admin.register(RoutineExercise)
class RoutineExerciseAdmin(admin.ModelAdmin):
    list_display = ('routine', 'machine', 'order')
    list_filter = ('routine',)
    search_fields = ('routine__name', 'machine__name')
    autocomplete_fields = ('routine', 'machine')


class WorkoutSetInline(admin.TabularInline):
    model = WorkoutSet
    extra = 0
    autocomplete_fields = ('machine',)


@admin.register(WorkoutSession)
class WorkoutSessionAdmin(admin.ModelAdmin):
    list_display = ('user', 'routine', 'date', 'status', 'started_at', 'finished_at')
    list_filter = ('date', 'routine', 'status')
    search_fields = ('user__username', 'routine__name')
    inlines = (WorkoutSetInline,)


@admin.register(WorkoutSet)
class WorkoutSetAdmin(admin.ModelAdmin):
    list_display = ('machine', 'session', 'load', 'reps', 'created_at')
    list_filter = ('created_at', 'machine')
    search_fields = ('machine__name', 'session__user__username')
    autocomplete_fields = ('session', 'machine')


@admin.register(BodyCheckIn)
class BodyCheckInAdmin(admin.ModelAdmin):
    list_display = ('user', 'date', 'body_weight_kg', 'took_creatine', 'updated_at')
    list_filter = ('date', 'took_creatine')
    search_fields = ('user__username', 'notes')
