# DreamLite Studio local

Genera imágenes con DreamLite Mobile en tu propia computadora, sin API keys. Funciona en **Mac (Apple Silicon), Windows y Linux**. La interfaz es una página HTML sin CDN, servida por un servidor Python estándar en http://127.0.0.1:8791. Tras la primera preparación, funciona sin internet.

El proyecto no redistribuye pesos: el instalador los descarga de Hugging Face. Los pesos de DreamLite tienen licencia CC BY-NC 4.0, solo para uso no comercial.

## Qué motor usa cada equipo

| Equipo | Motor | Pesos | Memoria |
|---|---|---|---|
| Mac Apple Silicon (M1 o posterior) | MFLUX / MLX, copia Q4 | ~1,5 GB (descarga ~5 GB) | ~1,3 GB |
| Windows o Linux con GPU NVIDIA | PyTorch + CUDA | ~5 GB | 8 GB de VRAM o más; con menos, los modelos se turnan entre CPU y GPU |
| Windows o Linux sin GPU NVIDIA | PyTorch en CPU | ~5 GB | ~5,2 GB de RAM; recomendado un PC con 8 GB |

Mac Intel no está soportado porque PyTorch ya no publica versiones para Mac Intel.

## Windows

1. Doble clic en `preparar.bat`. Necesita internet y unos 9 GB libres; con GPU NVIDIA, unos 4 GB más por PyTorch con CUDA. Si no tienes `uv`, el instalador lo instala (https://docs.astral.sh/uv/). `uv` descarga Python 3.12 por su cuenta, así que no necesitas instalar Python.
2. Doble clic en `iniciar.bat`. El navegador se abre en http://127.0.0.1:8791.

## Mac Apple Silicon y Linux

1. `bash preparar.sh`. Si no tienes `uv`, el instalador lo instala.
2. `bash iniciar.sh` y abre http://127.0.0.1:8791.

Si el puerto está ocupado, usa otro: `PORT=8792 bash iniciar.sh`. En Windows: `set PORT=8792` y luego `iniciar.bat`.

## Cómo funciona

El servidor elige el motor solo:
- En Mac Apple Silicon llama a `mflux-generate-dreamlite`.
- En Windows y Linux llama a `motor_torch.py` (diffusers `DreamLiteMobilePipeline`).

El motor se carga en cada generación y se cierra al terminar, para liberar memoria entre solicitudes. Solo corre un trabajo a la vez.

En CPU, `motor_torch.py` trabaja en dos fases:
1. Codifica el texto con Qwen3-VL en bfloat16.
2. Libera Qwen3-VL y corre la UNet y el VAE en float32.

Hace esto porque las convoluciones en bfloat16 son lentísimas en CPU. En las pruebas en Apple Silicon, se quedaban colgadas.

Otras características:
- 4 pasos.
- Sin CFG ni negative prompt (DreamLite Mobile los tiene destilados).
- 1024 es la resolución nativa; 512 y 768 son experimentales.

Variables opcionales:
- `DREAMLITE_DISPOSITIVO=cpu` fuerza la CPU aunque haya GPU.
- `DREAMLITE_DISPOSITIVO=cuda-ahorro` turna los modelos aunque sobre VRAM.
- `DREAMLITE_MOTOR=torch` usa PyTorch también en Mac Apple Silicon, solo para pruebas.

Si una GPU sin bfloat16 (GTX 16xx, RTX 20xx) devuelve una imagen negra, el motor avisa. En ese caso prueba con `DREAMLITE_DISPOSITIVO=cpu`.

## Validación (02-12-2026)

- **Mac Apple Silicon, MLX:** una generación real de 512 × 512, con semilla 1042, en 4,4 s y con un pico de memoria MLX de 1,23 GB.
- **Motor PyTorch en CPU** (probado en un Mac Apple Silicon con `DREAMLITE_MOTOR=torch`, PyTorch 2.15, diffusers 0.43.0, transformers 5.25.1):
  - pasó de punta a punta por el servidor: 1024 × 1024 en 4 pasos, 13,2 s de generación (2,4 s por paso), PNG servido;
  - pico de 5,2 GB de RAM;
  - el codificador de texto se cargó con pesos aleatorios, porque en esa máquina no había disco para sus 4,3 GB. Se probó el camino y el tiempo, no la calidad de la imagen.
- **Windows y Linux reales: todavía no probados.** `preparar.bat`, `preparar.ps1` e `iniciar.bat` no se ejecutaron en Windows. En un PC de alumno la CPU será varias veces más lenta que la del Mac de prueba.

## Fuentes

- https://github.com/ByteVisionLab/DreamLite
- https://huggingface.co/carlofkl/DreamLite-mobile (rama `diffusers`)
- https://github.com/mflux-community/mflux/blob/main/src/mflux/models/dreamlite/README.md
