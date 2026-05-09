from django import forms

from .models import Machine, Routine, WorkoutSet


class MachineForm(forms.ModelForm):
    class Meta:
        model = Machine
        fields = ('name', 'photo', 'load_type')
        widgets = {
            'name': forms.TextInput(attrs={
                'placeholder': 'Ej: Prensa 45',
                'autocomplete': 'off',
            }),
        }


class RoutineForm(forms.ModelForm):
    class Meta:
        model = Routine
        fields = ('name', 'description')
        widgets = {
            'name': forms.TextInput(attrs={
                'placeholder': 'Ej: Pecho y triceps',
                'autocomplete': 'off',
            }),
            'description': forms.Textarea(attrs={
                'rows': 3,
                'placeholder': 'Notas opcionales',
            }),
        }


class WorkoutSetForm(forms.ModelForm):
    class Meta:
        model = WorkoutSet
        fields = ('load', 'reps')
        widgets = {
            'load': forms.NumberInput(attrs={
                'inputmode': 'decimal',
                'step': '0.5',
                'placeholder': 'Carga',
                'autocomplete': 'off',
            }),
            'reps': forms.NumberInput(attrs={
                'inputmode': 'numeric',
                'min': '1',
                'placeholder': 'Reps',
                'autocomplete': 'off',
            }),
        }
