## Prueba rápida

### 1) Arrancar el servidor

```bash
python3 fake_webshell.py
```

### 2) Probar con navegador

Abre:

- http://127.0.0.1:8000/

### 3) Probar con curl

```bash
curl "http://127.0.0.1:8000/shell?cmd=help"
curl "http://127.0.0.1:8000/shell?cmd=date"
curl "http://127.0.0.1:8000/shell?cmd=ls"
curl "http://127.0.0.1:8000/shell?cmd=cat%20/readme.txt"
```
