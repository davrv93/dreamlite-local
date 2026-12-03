"""Motor DreamLite para Windows y Linux (PyTorch + diffusers).

En Mac Apple Silicon el servidor usa MFLUX/MLX; aqui va todo lo demas.
Se ejecuta una vez por imagen y termina, asi la memoria se libera entre generaciones.

  python motor_torch.py --model models/dreamlite-mobile-diffusers --prompt "..." \
      --seed 42 --width 1024 --height 1024 --output images/x.png
"""
import argparse, os, sys, time

os.environ.setdefault('HF_HUB_OFFLINE', '1')
os.environ.setdefault('TRANSFORMERS_OFFLINE', '1')
os.environ.setdefault('HF_HUB_DISABLE_TELEMETRY', '1')


def log(msg):
    print(msg, flush=True)


def elegir_dispositivo(torch):
    """Devuelve (dispositivo, dtype, descargar_a_cpu).

    - GPU NVIDIA: bfloat16 si la tarjeta lo soporta (RTX 30xx en adelante), si no float16.
      Con menos de 8 GB de VRAM los modelos se turnan entre CPU y GPU (enable_model_cpu_offload).
    - Sin GPU NVIDIA: CPU; el texto en bfloat16 y la imagen en float32 (ver preparar_cpu).
    """
    forzado = os.environ.get('DREAMLITE_DISPOSITIVO', '').lower()
    if forzado != 'cpu' and torch.cuda.is_available():
        nombre = torch.cuda.get_device_name(0)
        vram = torch.cuda.get_device_properties(0).total_memory / 2**30
        dtype = torch.bfloat16 if torch.cuda.is_bf16_supported() else torch.float16
        turnar = vram < 8 or forzado == 'cuda-ahorro'
        log(f'GPU: {nombre}, {vram:.1f} GB de VRAM, {str(dtype).replace("torch.", "")}'
            + (', turnando modelos entre CPU y GPU' if turnar else ''))
        return 'cuda', dtype, turnar
    hilos = os.cpu_count() or 4
    torch.set_num_threads(max(1, hilos))
    log(f'Sin GPU NVIDIA: se usa la CPU ({hilos} hilos). Tarda mas, pero funciona.')
    return 'cpu', torch.bfloat16, False


def preparar_cpu(torch, pipe, prompt):
    """En CPU, las convoluciones en bfloat16 son lentisimas (en Apple Silicon se quedan
    colgadas). Se hace en dos fases: el texto con Qwen3-VL en bfloat16, luego se libera
    Qwen3-VL (4,3 GB) y la UNet y el VAE corren en float32 (1,6 GB). Pico: unos 5 GB."""
    emb = pipe.encode_prompt(mode='generate', prompts=[f'[Generate]: {prompt}'], device=torch.device('cpu'),
                             dtype=torch.float32, max_sequence_length=200)
    # meta = sin memoria; float32 hace que el pipeline prepare los latentes en float32
    pipe.text_encoder.to(device='meta', dtype=torch.float32)
    pipe.unet.to(torch.float32)
    pipe.vae.to(torch.float32)
    pipe.__class__ = type('DreamLiteCPU', (pipe.__class__,), {
        '_execution_device': property(lambda self: torch.device('cpu')),
        'encode_prompt': lambda self, **kw: emb,
    })


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--model', required=True)
    ap.add_argument('--prompt', required=True)
    ap.add_argument('--seed', type=int, default=42)
    ap.add_argument('--width', type=int, default=1024)
    ap.add_argument('--height', type=int, default=1024)
    ap.add_argument('--steps', type=int, default=4)
    ap.add_argument('--output', required=True)
    a = ap.parse_args()

    t0 = time.monotonic()
    log('Cargando PyTorch y diffusers...')
    import torch
    from diffusers import DreamLiteMobilePipeline
    from diffusers.utils import logging as dlog
    dlog.set_verbosity_error()  # avisos internos de diffusers que no le sirven al alumno

    dispositivo, dtype, turnar = elegir_dispositivo(torch)
    log('Cargando el modelo (texto Qwen3-VL, UNet y VAE)...')
    pipe = DreamLiteMobilePipeline.from_pretrained(a.model, torch_dtype=dtype, local_files_only=True)
    if turnar:
        pipe.enable_model_cpu_offload()
    else:
        pipe.to(dispositivo)
    log(f'Modelo cargado en {time.monotonic() - t0:.1f} s. Generando {a.width} x {a.height}, {a.steps} pasos...')

    t1 = time.monotonic()
    gen = torch.Generator(device='cpu').manual_seed(a.seed)
    with torch.inference_mode():
        if dispositivo == 'cpu':
            preparar_cpu(torch, pipe, a.prompt)
            log(f'Texto codificado en {time.monotonic() - t1:.1f} s. Difusion en float32...')
        img = pipe(prompt=a.prompt, width=a.width, height=a.height,
                   num_inference_steps=a.steps, generator=gen).images[0]
    # float16 puede desbordarse en GPUs sin bfloat16 y devolver una imagen negra
    if img.getextrema() in (((0, 0), (0, 0), (0, 0)),):
        log('La imagen salio negra (desborde numerico). Prueba con DREAMLITE_DISPOSITIVO=cpu.')
        sys.exit(3)
    os.makedirs(os.path.dirname(os.path.abspath(a.output)), exist_ok=True)
    img.save(a.output)
    log(f'Imagen lista en {time.monotonic() - t1:.1f} s (total {time.monotonic() - t0:.1f} s).')
    if dispositivo == 'cuda':
        log(f'Pico de VRAM: {torch.cuda.max_memory_allocated() / 2**30:.2f} GB')


if __name__ == '__main__':
    main()
