# GymTracker

PWA privada para registrar entrenamientos de gimnasio. Este MVP usa Django, Django Templates, HTMX y SQLite.

## Requisitos

- Python 3.12 o superior
- pip

## Instalacion local

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

Luego abre:

- App: http://127.0.0.1:8000/
- Admin: http://127.0.0.1:8000/admin/

## Despliegue en Ubuntu

Para subirlo al servidor sin interferir con tu pagina actual, usa el puerto `8010` para GymTracker y no subas el `.venv` de Windows.

Lee [DEPLOY_UBUNTU.md](DEPLOY_UBUNTU.md).

## Funcionalidad incluida

- Login con usuarios de Django.
- Modelos iniciales:
  - Machine
  - Routine
  - RoutineExercise
  - WorkoutSession
  - WorkoutSet
- Admin configurado para gestionar maquinas, rutinas y entrenamientos.
- Listado mobile-first de maquinas.
- Formulario para crear maquinas con foto.
- Configuracion de `MEDIA_URL` y `MEDIA_ROOT` para imagenes subidas en desarrollo.

## Siguiente etapa sugerida

Implementar el flujo principal:

1. Seleccionar rutina del dia.
2. Ver maquinas de la rutina como tarjetas.
3. Registrar carga y repeticiones.
4. Guardar series con HTMX sin salir de la pantalla.
5. Mostrar series de hoy y ultimo registro anterior.
