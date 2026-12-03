import argparse
from contextlib import redirect_stdout
import json
from pathlib import Path
import sys

from . import DetectorError, DetectorML, as_contract

def main() -> int:
    parser = argparse.ArgumentParser(description='P3-03: detector CPU de luminarias, enchufes e interruptores.')
    parser.add_argument('image', type=Path, help='Planta PNG o JPG, sin leyendas/tablas.')
    parser.add_argument('--weights', type=Path, help='Ruta local a los mismos pesos aprobados; verifica SHA-256.')
    parser.add_argument('--contract', action='store_true', help='Solo type/x/y para el contrato del equipo.')
    parser.add_argument('--output', type=Path, help='Guardar JSON; por defecto se escribe en stdout.')
    args = parser.parse_args()
    try:
        with redirect_stdout(sys.stderr):
            detections = DetectorML(args.weights).detectar(args.image)
        payload = as_contract(detections) if args.contract else detections
        text = json.dumps(payload, ensure_ascii=False, indent=2, allow_nan=False)
        if args.output:
            args.output.write_text(text+'\n', encoding='utf-8')
        else:
            print(text)
        return 0
    except (DetectorError, OSError) as exc:
        print(json.dumps({'error': type(exc).__name__, 'detail': str(exc)}, ensure_ascii=False), file=sys.stderr)
        return 2

if __name__ == '__main__':
    raise SystemExit(main())
