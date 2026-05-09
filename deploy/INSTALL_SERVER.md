# Instalacion en Ubuntu Server

Esta guia asume:

- Usuario Ubuntu: `fran`
- Carpeta del proyecto: `/home/fran/gymtracker`
- IP Tailscale: `100.91.196.27`
- Puerto privado de GymTracker: `8010`

Tu pagina actual no se toca. No se usa `80`, `443` ni `8001`.

## 1. Clonar repo

```bash
cd /home/fran
git clone URL_DE_TU_REPO gymtracker
cd gymtracker
```

Si el repo ya existe:

```bash
cd /home/fran/gymtracker
git pull
```

## 2. Preparar entorno

```bash
bash deploy/setup_ubuntu.sh
```

## 3. Cambiar secret key

Edita:

```bash
nano .env.production
```

Cambia esta linea:

```text
DJANGO_SECRET_KEY=change-this-before-running
```

Puedes generar una clave con:

```bash
python - <<'PY'
from django.core.management.utils import get_random_secret_key
print(get_random_secret_key())
PY
```

## 4. Probar manualmente

```bash
source .venv/bin/activate
set -a && source .env.production && set +a
gunicorn gymtracker.wsgi:application --bind 0.0.0.0:8010
```

Desde tu iPhone con Tailscale activo:

```text
http://100.91.196.27:8010/
```

Deten la prueba con `Ctrl+C`.

## Media si usas Nginx

Si mas adelante pones GymTracker detras de Nginx, agrega esto al bloque de GymTracker para que las fotos de maquinas se vean:

```nginx
location /static/ {
    alias /home/fran/gymtracker/staticfiles/;
}

location /media/ {
    alias /home/fran/gymtracker/media/;
}
```

## 5. Dejarlo como servicio

```bash
sudo cp deploy/gymtracker.service /etc/systemd/system/gymtracker.service
sudo systemctl daemon-reload
sudo systemctl enable gymtracker
sudo systemctl start gymtracker
sudo systemctl status gymtracker
```

Ver logs:

```bash
journalctl -u gymtracker -f
```

Reiniciar despues de actualizar codigo:

```bash
cd /home/fran/gymtracker
git pull
source .venv/bin/activate
pip install -r requirements.txt
python manage.py migrate
python manage.py collectstatic --noinput
sudo systemctl restart gymtracker
```

## 6. Firewall opcional

Si usas `ufw`, permite el puerto solo por Tailscale:

```bash
sudo ufw allow in on tailscale0 to any port 8010 proto tcp
```

Comprobar:

```bash
sudo ss -tulpn | grep 8010
```
