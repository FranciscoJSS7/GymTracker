# Despliegue privado en Ubuntu Server

Este proyecto debe correr separado de tu pagina actual. No uses los puertos `80`, `443` ni `8001`.

Puerto recomendado para GymTracker:

```text
8010
```

## Importante

No subas el `.venv` creado en Windows. En Ubuntu crea un entorno virtual nuevo.

Tampoco necesitas tocar el bloque actual de Nginx para tu pagina web si vas a probar por Tailscale directo al puerto `8010`.

## Preparar proyecto

```bash
cd /ruta/gymtracker
python3 -m venv .venv
source .venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt
python manage.py migrate
python manage.py collectstatic
python manage.py seed_gym
```

## Variables de entorno

Para una prueba privada por Tailscale:

```bash
export DJANGO_DEBUG=False
export DJANGO_SECRET_KEY='cambia-esto-por-un-secreto-largo'
export DJANGO_ALLOWED_HOSTS='127.0.0.1,localhost,IP_TAILSCALE_DEL_SERVIDOR,NOMBRE_TAILSCALE'
export DJANGO_CSRF_TRUSTED_ORIGINS='http://IP_TAILSCALE_DEL_SERVIDOR:8010,http://NOMBRE_TAILSCALE:8010'
export DJANGO_SERVE_MEDIA=True
```

Reemplaza `IP_TAILSCALE_DEL_SERVIDOR` por la IP real de Tailscale.

## Ejecutar sin tocar Nginx

Para probar desde tu iPhone por Tailscale:

```bash
source .venv/bin/activate
gunicorn gymtracker.wsgi:application --bind 0.0.0.0:8010
```

Con esta configuracion, WhiteNoise sirve los archivos estaticos y Django sirve `media/` para este MVP privado. Cuando lo pongas detras de Nginx, Nginx puede encargarse de `staticfiles/` y `media/`.

Luego abre:

```text
http://IP_TAILSCALE_DEL_SERVIDOR:8010/
```

## Ejecutar detras de Nginx mas adelante

Si despues quieres ponerlo detras de Nginx sin tocar la pagina actual, usa Gunicorn solo en localhost:

```bash
gunicorn gymtracker.wsgi:application --bind 127.0.0.1:8010
```

Tu pagina actual puede seguir usando:

```text
80 -> nginx -> 127.0.0.1:8001
```

GymTracker quedaria separado:

```text
nginx opcional -> 127.0.0.1:8010
```

## Comprobar puertos

```bash
sudo ss -tulpn
```

Debe verse algo como:

```text
127.0.0.1:8001  pagina actual
0.0.0.0:8010    gymtracker si pruebas directo por Tailscale
```
