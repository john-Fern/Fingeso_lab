"""Prepara una copia privada para una futura corrida. No llama al entrenador."""
from hashlib import sha256
import json
from pathlib import Path
from shutil import copyfile
from tempfile import TemporaryDirectory

from PIL import Image
import yaml

from tools.ml6.inference import ROOT, MODELS
from tools.ml6.evaluate import verify


def prepare():
    target = ROOT/".runtime/fusion/combinado"
    if target.exists():
        raise FileExistsError(target)
    target.parent.mkdir(exist_ok=True, parents=True)
    recipe = yaml.safe_load((ROOT/"tools/ml6/proximo.yaml").read_text(encoding="utf8"))
    weights, fingerprint = MODELS["last"]
    verify(weights, fingerprint)
    expected_manifest = "90ea26f9b287e2c937ee9f53b47829be9151e6c33273332f26a8e4319ffbcc6e"
    seen = set()
    manifest = []
    with TemporaryDirectory(dir=target.parent) as tmp:
        stage = Path(tmp)/"data"
        for group in ("train","val"):
            for sub in ("images","labels"):
                (stage/sub/group).mkdir(parents=True)
            for source, sizes in (("ml6",(660,30)),("contexto",(1536,192))):
                directory = ROOT/".runtime"/source/"data"
                images = sorted((directory/"images"/group).glob("*.png"))
                if len(images) != sizes[group=="val"]:
                    raise ValueError(f"Inventario inesperado {source}/{group}")
                for path in images:
                    with Image.open(path) as im:
                        digest = sha256(im.convert("RGB").tobytes()).hexdigest()
                    if digest in seen:
                        raise ValueError(f"Píxeles duplicados en {path.name}")
                    seen.add(digest)
                    label = directory/"labels"/group/(path.stem+".txt")
                    name = source+"-"+path.stem
                    copyfile(path,stage/"images"/group/(name+".png"))
                    copyfile(label,stage/"labels"/group/(name+".txt"))
                    manifest.append([group,name,digest,sha256(label.read_bytes()).hexdigest()])
        encoded = json.dumps(manifest).encode("ascii")
        if sha256(encoded).hexdigest() != expected_manifest:
            raise ValueError("El conjunto o sus etiquetas difieren del inventario aprobado")
        (stage/"manifest.json").write_bytes(encoded)
        (stage/"data.yaml").write_text(yaml.safe_dump(dict(path=target.as_posix(),
            train="images/train",val="images/val",names=["luminaria","enchufe","interruptor"])))
        recipe.update(model=str(weights),data=str(target/"data.yaml"),project=str(target/"runs"))
        (stage/"train.yaml").write_text(yaml.safe_dump(recipe))
        stage.rename(target)
    print(f"{len(manifest)} archivos de imagen verificados. Configuración preparada.")


if __name__=="__main__":
    prepare()
