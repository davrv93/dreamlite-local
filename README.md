# DreamLite Studio local

Mac Apple Silicon. Interfaz HTML sin CDN, servidor HTTP Python estandar en 127.0.0.1:8791, inferencia MFLUX/MLX local. No es inferencia dentro del navegador. El paquete no redistribuye pesos. DreamLite es para investigacion no comercial.

1. Instala `uv` si no lo tienes (`brew install uv`). Necesitas Python 3 para el servidor.
2. Ejecuta `bash preparar.sh` con internet. MFLUX descarga los pesos originales (aprox. 5 GB) y guarda una copia Q4 (aprox. 1.5 GB); ambas pueden ocupar disco hasta que limpies la cache manualmente. No borres la cache sin comprobar que el modelo guardado arranca offline.
3. Ejecuta `bash iniciar.sh` y abre http://127.0.0.1:8791 .
4. Desconecta internet si quieres comprobar la inferencia local. Pulsa Generar imagen. PNG en `images/`.

El motor se carga por cada generacion para liberar memoria entre solicitudes. Solo un trabajo simultaneo. Barra indeterminada y registro real, sin porcentajes inventados. 1024 es la resolucion nativa; las menores son experimentales. Sin CFG ni negative prompt en Mobile.

Si la preparacion falla, revisa la terminal; el proyecto depende de una version de MFLUX que incluya DreamLite. Si el puerto esta ocupado: `PORT=8792 bash iniciar.sh`.

Fuentes: https://github.com/mflux-community/mflux/blob/main/src/mflux/models/dreamlite/README.md y https://github.com/ByteVisionLab/DreamLite .

Validacion (02-12-2026, Mac Apple Silicon): servidor levantado (`ready: true`) y una generacion real con `mflux-generate-dreamlite` (mflux 0.24.0): 512 x 512, semilla 1042, 4,4 s y 1,23 GB de pico de memoria MLX.
