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

## Instalacion lista

Hay archivos listos en `deploy/` para tu IP Tailscale `100.91.196.27`:

- `deploy/gymtracker.env.example`
- `deploy/gymtracker.service`
- `deploy/setup_ubuntu.sh`
- `deploy/INSTALL_SERVER.md`

Sigue la guia corta:

```bash
cat deploy/INSTALL_SERVER.md
```

## Variables de entorno

Para una prueba privada por Tailscale, el archivo `.env.production` debe quedar asi:

```text
DJANGO_DEBUG=False
DJANGO_SECRET_KEY=cambia-esto-por-un-secreto-largo
DJANGO_ALLOWED_HOSTS=127.0.0.1,localhost,100.91.196.27
DJANGO_CSRF_TRUSTED_ORIGINS=http://100.91.196.27:8010
DJANGO_SERVE_MEDIA=True
```

## Ejecutar sin tocar Nginx

Para probar desde tu iPhone por Tailscale:

```bash
source .venv/bin/activate
gunicorn gymtracker.wsgi:application --bind 0.0.0.0:8010
```

Con esta configuracion, WhiteNoise sirve los archivos estaticos y Django sirve `media/` para este MVP privado. Cuando lo pongas detras de Nginx, Nginx puede encargarse de `staticfiles/` y `media/`.

Luego abre:

```text
http://100.91.196.27:8010/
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

Si lo pones detras de Nginx, agrega alias para archivos subidos y estaticos dentro del bloque de GymTracker:

```nginx
location /static/ {
    alias /home/fran/gymtracker/staticfiles/;
}

location /media/ {
    alias /home/fran/gymtracker/media/;
}
```

El alias `/media/` es necesario para que se vean las fotos subidas de las maquinas.

## Comprobar puertos

```bash
sudo ss -tulpn
```

Debe verse algo como:

```text
127.0.0.1:8001  pagina actual
0.0.0.0:8010    gymtracker si pruebas directo por Tailscale
```
