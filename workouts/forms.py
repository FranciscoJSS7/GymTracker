from django import forms

from .models import BodyCheckIn, Machine, Routine, WorkoutSet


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


class BodyCheckInForm(forms.ModelForm):
    class Meta:
        model = BodyCheckIn
        fields = ('body_weight_kg', 'took_creatine', 'notes')
        widgets = {
            'body_weight_kg': forms.NumberInput(attrs={
                'inputmode': 'decimal',
                'step': '0.1',
                'placeholder': 'Ej: 66.4',
                'autocomplete': 'off',
            }),
            'notes': forms.Textarea(attrs={
                'rows': 4,
                'placeholder': 'Energia, comida, sueno o algo relevante del dia',
            }),
        }
