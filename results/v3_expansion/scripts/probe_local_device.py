"""Read generic accelerator capacity only, without loading any model."""
import subprocess
import mlx.core as mx
from expansion_common import OUT, provenance, write_json

info = mx.device_info(mx.gpu)
memory = int(subprocess.check_output(['sysctl', '-n', 'hw.memsize'], text=True).strip())
result = {**provenance('local_device_capacity_probe'), 'status': 'completed',
          'gpu_available': mx.is_available(mx.gpu), 'physical_memory_bytes': memory,
          'device': {k: v for k, v in info.items() if k in ('device_name', 'architecture', 'max_recommended_working_set_size', 'max_buffer_length', 'memory_size')},
          'actual_corpus_size': 0, 'models': [], 'detectors': [], 'attacks': [],
          'scope': 'Generic hardware capacity, not hostname/serial identity; no model loaded or text generated.',
          'initial_restricted_probe': {'status': 'failed_before_model_load', 'reason': 'Metal device inaccessible in restricted process',
                                       'log': 'results/v3_expansion/verification/gpu_probe_initial.log'}}
write_json(OUT / 'preflight/device.json', result)
print(result['gpu_available'], result['physical_memory_bytes'], result['device'])
