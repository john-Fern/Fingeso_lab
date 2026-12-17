"""Visor local de inferencia. Ejecutar desde la raíz con python -m tools.ml6.compare."""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from hashlib import file_digest
import json
import os
from pathlib import Path
import tkinter as tk
from tkinter import filedialog, ttk

from PIL import Image, ImageTk
from tools.ml6.evaluate import REFERENCE, ROOT, locate, match, verify
from tools.ml6.inference import (CATEGORIES, COMBINED_WEIGHTS, CONTEXT_WEIGHTS, DEFAULT, FOLDER, GEOMETRIES, MODELS, MODES,
                                 read_image)
from tools.ml6.sweep import VALIDATION

from tools.ml6.fusion import MIXED, ROUTES, alternatives, collect, filter_profile, BASE_CUTS, OPTIMIZED

COLORS = dict(zip(CATEGORIES, ("#cd7200","#2262d5","#008561")))
PRESETS = {
    "Base publicada": ("publicado","original",DEFAULT),
    "Candidato sin ajuste": ("last","original",DEFAULT),
    "Uniforme": ("last","segmento_768",(.50,.50,.50)),
    "Por categoría": ("last","segmento_768",(.60,.50,.35)),
    "Mayor F1 micro": ("last","escala_067",(.60,.35,.35)),
}
AVAILABLE = MODELS | {k:v for k,v in CONTEXT_WEIGHTS.items() if v[0].is_file()}
for name in sorted(CONTEXT_WEIGHTS):
    if name in AVAILABLE:
        PRESETS["Contexto "+name[-1]] = (name, "original", DEFAULT)
for model, (geom, cuts) in OPTIMIZED.items():
    if model in AVAILABLE:
        PRESETS[model[-1]+" optimizado"] = (model, geom, cuts)
if "contexto-A" in AVAILABLE and MODELS["last"][0].is_file():
    for model, label in zip(MIXED, ("Especialistas", "Base + luminarias A")):
        AVAILABLE[model] = None
        PRESETS[label] = (model, OPTIMIZED["contexto-A"][0], (OPTIMIZED["contexto-A"][1][0], *BASE_CUTS[1:]))
for key, weights in COMBINED_WEIGHTS.items():
    if weights[0].is_file():
        AVAILABLE[key] = weights
if "combinado-last" in AVAILABLE:
    PRESETS["Combinado · última época"] = ("combinado-last", "original", DEFAULT)
if "combinado" in AVAILABLE:
    cuts = (.35, .35, .60)
    AVAILABLE["combinado-multi"] = None
    PRESETS.update({
        "Combinado inicial": ("combinado", "original", DEFAULT),
        "Combinado ajustado": ("combinado", "original", cuts),
        "Combinado 512": ("combinado", "segmento_512", cuts),
        "Combinado multiescala": ("combinado-multi", "segmento_512", cuts),
    })
    labels = {"por-clase-768": "Combinado · tomas 768", "por-clase": "Combinado por clase",
              "especialistas-I": "Especialistas I", "especialistas-LI": "Especialistas L+I"}
    for profile, config in alternatives(cuts).items():
        key = config[0]
        if all(name in AVAILABLE and (AVAILABLE[name] is None or AVAILABLE[name][0].is_file())
               for name, _ in ROUTES[key]):
            AVAILABLE[key] = None
            PRESETS[labels[profile]] = config
GEOMS = dict(zip(("Original · 640 / 128", "Escala 67 %", "Escala 125 %", "512 / 128",
                  "768 / 128","640 / 0","640 / 256"), GEOMETRIES))
FILTERS = dict(zip(("Región + NMS","Solo NMS","Solo región","Sin filtro global"), MODES))


def catalog():
    folder = ROOT/".runtime/ml6"
    files, truth, blocked = {}, {}, set()
    if (folder/"cases.json").exists():
        verify(folder/"cases.json", REFERENCE)
        cases = json.loads((folder/"cases.json").read_text(encoding="utf8"))
        for row in cases:
            if row["name"] in VALIDATION:
                truth[row["sha256"]] = row["objects"]
                if os.environ.get("ML_POC"):
                    files[row["name"]] = locate(folder,Path(os.environ["ML_POC"]),row)
            else:
                blocked.add(row["sha256"])
    if (FOLDER/"fuentes.json").exists():
        data = json.loads((FOLDER/"fuentes.json").read_text(encoding="utf8"))
        blocked.update(r["sha256"] for r in data["reserved"].values())
    for p in sorted((ROOT/"tests/fixtures/ml").glob("0[1-5]_*.png")):
        files[p.stem] = p
        ref = json.loads(p.with_suffix(".json").read_text(encoding="utf8"))
        truth[ref["image_sha256"]] = ref["symbols"]
    private = ROOT/".runtime/contexto/desarrollo"
    if (private/"casos.json").exists():
        from tools.ml6.context_eval import extra
        for row in extra():
            files[row["name"]] = private/row["file"]
            truth[row["sha256"]] = row["objects"]
    return files, truth, blocked


def pairing(truth, pred):
    if truth and "reference_id" in truth[0]:
        from tools.evaluate_ml_fixtures import metrics
        indices = {r["reference_id"]:i for i,r in enumerate(truth)}
        return {indices[r["reference_id"]]:r["prediction_index"]
                for r in metrics(pred,truth)[2]}
    return match(truth or [],pred)


class Engine:
    """Solo el hilo de cálculo accede a las instancias de YOLO."""
    def __init__(self):
        self.files, self.truth, self.blocked = catalog()
        self.models = {}

    def run(self, path, model, geometry):
        if (FOLDER/"reserva") in path.resolve().parents:
            raise ValueError("Plano reservado para la evaluación final")
        with path.open("rb") as f:
            key = file_digest(f, "sha256").hexdigest()
        if key in self.blocked:
            raise ValueError("Imagen reservada. Seleccione un plano de desarrollo.")
        image = read_image(path)
        boxes, seconds = collect(path,model,geometry,self.models)
        return image, boxes, seconds, self.truth.get(key)


class Viewer:
    def __init__(self, root):
        self.root, self.engine = root, Engine()
        self.executor = ThreadPoolExecutor(1)
        self.future = self.path = self.image = None
        self.config = None
        self.pred = []
        root.title("Cubicación eléctrica   /   Laboratorio de inferencia")
        root.geometry(f"{min(1160,root.winfo_screenwidth()-40)}x{min(735,root.winfo_screenheight()-90)}")
        root.minsize(890,615)
        root.protocol("WM_DELETE_WINDOW", self.close)
        tk.Label(root,text="   LAB 6     /     Comparador YOLO11n      ·      CPU local",
                 font=("Segoe UI",14,"bold"),bg="#142a43",fg="white",anchor="w",pady=10).pack(fill="x")
        bar = ttk.Frame(root,padding=(12,8))
        bar.pack(fill="x")
        self.file = ttk.Combobox(bar,values=list(self.engine.files),state="readonly",width=26)
        self.file.pack(side="left")
        self.file.bind("<<ComboboxSelected>>", lambda _: self.open(self.engine.files[self.file.get()]))
        ttk.Button(bar,text="Abrir PNG o JPG…",command=self.browse).pack(side="left",padx=6)
        self.status = ttk.Label(bar,text="Elige un plano de desarrollo.")
        self.status.pack(side="left",padx=6)
        side = ttk.Frame(root,padding=(14,0,14,3))
        side.pack(side="left",fill="y")

        def combo(label, keys, callback):
            ttk.Label(side,text=label).pack(anchor="w",pady=(3,0))
            item = ttk.Combobox(side,values=list(keys),state="readonly",width=26)
            item.pack(fill="x")
            item.current(0)
            item.bind("<<ComboboxSelected>>",callback)
            return item

        self.profile = combo("Configuración rápida", PRESETS, self.preset)
        self.model = combo("Pesos", AVAILABLE, self.changed)
        self.geometry = combo("Segmento principal / solape", GEOMS, self.changed)
        self.mode = combo("Duplicados", FILTERS, self.changed)
        self.sliders, self.labels = [], []
        self.link = tk.BooleanVar(value=False)
        ttk.Checkbutton(side,text="Vincular umbrales",variable=self.link,
                        command=lambda: self.slide(0)).pack(anchor="w",pady=(5,0))
        for i,k in enumerate(CATEGORIES):
            label = tk.Label(side,fg=COLORS[k],font=("Segoe UI",10,"bold"),text=k.capitalize())
            label.pack(anchor="w")
            slider = tk.Scale(side,orient="horizontal",from_=25,to=95,showvalue=False,
                              highlightthickness=0,command=lambda _,i=i:self.slide(i))
            slider.pack(fill="x",pady=(0,2))
            self.labels.append(label)
            self.sliders.append(slider)
        self.show = tk.BooleanVar(value=True)
        self.refs = tk.BooleanVar(value=True)
        ttk.Checkbutton(side,text="Mostrar detecciones",variable=self.show,
                        command=self.draw).pack(anchor="w")
        ttk.Checkbutton(side,text="Marcar errores conocidos",variable=self.refs,
                        command=self.draw).pack(anchor="w")
        ttk.Label(side,text="Anillo rojo  ·  omisión\nCruz violeta  ·  falsa alarma",
                  foreground="#536477").pack(anchor="w",pady=4)
        self.go = ttk.Button(side,text="Ejecutar de nuevo",command=self.run)
        self.go.pack(fill="x",pady=4)
        footer = ttk.Frame(root,padding=6)
        footer.pack(side="bottom",fill="x")
        for text, action in [("Ajustar",self.fit),("−",lambda:self.zoom(.8)),("+",lambda:self.zoom(1.25))]:
            ttk.Button(footer,text=text,command=action,width=8).pack(side="left")
        self.summary = ttk.Label(footer,text="Rueda para acercar · Arrastra para desplazar")
        self.summary.pack(side="left",padx=6)
        self.canvas = tk.Canvas(root,bg="#dde5ee",highlightthickness=0)
        self.canvas.pack(expand=True,fill="both")
        self.canvas.bind("<Configure>",lambda _: self.fit())
        self.canvas.bind("<MouseWheel>",lambda e:self.zoom(1.25 if e.delta>0 else .8,e.x,e.y))
        self.canvas.bind("<Button-1>",lambda e:setattr(self,"drag",(e.x,e.y)))
        self.canvas.bind("<B1-Motion>",self.pan)
        self.preset()

    def close(self):
        self.executor.shutdown(wait=False,cancel_futures=True)
        self.root.destroy()

    def browse(self):
        file = filedialog.askopenfilename(filetypes=[("Planos","*.png *.jpg *.jpeg")])
        if file:
            self.file.set(Path(file).name)
            self.open(Path(file))

    def open(self,path):
        self.path = path
        self.run()

    def preset(self,_=None):
        model, geom, cuts = PRESETS[self.profile.get()]
        self.model.set(model)
        self.geometry.current(list(GEOMETRIES).index(geom))
        self.mode.current(0)
        self.link.set(False)
        for slider,t in zip(self.sliders,cuts):
            slider.set(round(t*100))
        self.run()

    def slide(self,i):
        if self.link.get():
            for slider in self.sliders:
                slider.set(self.sliders[i].get())
        self.changed()

    def changed(self,_=None):
        cuts = tuple(s.get()/100 for s in self.sliders)
        if self.profile.get() and ((self.model.get(),GEOMS[self.geometry.get()],cuts)
                != PRESETS[self.profile.get()] or self.mode.current()):
            self.profile.set("")
        if self.request() != self.config and self.future is None:
            self.run()
        else:
            self.refresh()

    def request(self):
        return self.path,self.model.get(),GEOMS[self.geometry.get()]

    def run(self):
        if self.future is not None:
            return
        old = self.config
        self.config = self.request()
        self.image = None
        self.canvas.delete("all")
        self.refresh()
        if not self.path:
            return
        self.reset_view = old is None or old[0] != self.path or not hasattr(self,"scale")
        self.status.config(text="Procesando en CPU…")
        self.summary.config(text="")
        self.go.state(["disabled"])
        self.future = self.executor.submit(self.engine.run,*self.config)
        self.root.after(40,self.poll)

    def poll(self):
        if not self.future.done():
            self.root.after(40,self.poll)
            return
        result,self.future = self.future,None
        self.go.state(["!disabled"])
        if self.request() != self.config:
            self.config = None
            self.run()
            return
        try:
            self.image,self.boxes,sec,self.truth = result.result()
        except Exception as error:
            self.status.config(text=str(error)[:80])
            self.config = None
            return
        self.status.config(text=f"{self.image.width} × {self.image.height} px    ·    CPU {sec:.3f} s    ·    Rueda y arrastre")
        if self.reset_view:
            self.fit(redraw=False)
        self.refresh()

    def refresh(self):
        cuts = tuple(s.get()/100 for s in self.sliders)
        self.pred = filter_profile(self.boxes,self.config[1],cuts,FILTERS[self.mode.get()]) if self.image else []
        counts = Counter(p["type"] for p in self.pred)
        for k,label,t in zip(CATEGORIES,self.labels,cuts):
            label.config(text=f"{k.capitalize()}   {counts[k]}      ≥ {t:.2f}")
        if not self.image:
            return
        self.pairs = pairing(self.truth, self.pred)
        n,h = len(self.pred),len(self.pairs)
        score = (f"{h} aciertos   ·   {n-h} FP   ·   {len(self.truth)-h} omisiones"
                 if self.truth is not None else "Sin referencia cargada")
        self.summary.config(text=f"{n} detecciones    /    {score}")
        self.draw()

    def fit(self,redraw=True):
        if not self.image:
            return
        w,h = self.canvas.winfo_width(),self.canvas.winfo_height()
        self.scale = min(w/self.image.width,h/self.image.height)
        self.x = (w-self.image.width*self.scale)/2
        self.y = (h-self.image.height*self.scale)/2
        if redraw:
            self.draw()

    def zoom(self,factor,x=None,y=None):
        if not self.image:
            return
        if x is None:
            x,y = self.canvas.winfo_width()/2,self.canvas.winfo_height()/2
        rate = min(12,max(.01,self.scale*factor))/self.scale
        self.x,self.y = x+(self.x-x)*rate,y+(self.y-y)*rate
        self.scale *= rate
        self.draw()

    def pan(self,event):
        if self.image and hasattr(self,"drag"):
            self.x += event.x-self.drag[0]
            self.y += event.y-self.drag[1]
            self.drag = event.x,event.y
            self.draw()

    def draw(self):
        if not self.image:
            return
        c,z,u,v = self.canvas,self.scale,self.x,self.y
        c.delete("all")
        view = self.image.transform((c.winfo_width(),c.winfo_height()),Image.Transform.AFFINE,
                (1/z,0,-u/z,0,1/z,-v/z),Image.Resampling.BILINEAR,fillcolor="#dde5ee")
        self.photo = ImageTk.PhotoImage(view)
        c.create_image(0,0,image=self.photo,anchor="nw")
        if not self.show.get():
            return
        errors = self.refs.get() and self.truth is not None
        for i,p in enumerate(self.pred):
            l,t,r,b = p["bbox"]
            color = COLORS[p["type"]]
            c.create_rectangle(u+z*l,v+z*t,u+z*r,v+z*b,outline=color,width=2)
            if z>=.85:
                c.create_text(u+z*l,v+z*t,text=f'{p["confidence"]:.2f}',anchor="sw",fill=color)
            if errors and i not in self.pairs.values():
                x,y = u+z*p["x"],v+z*p["y"]
                for d in (-6,6):
                    c.create_line(x-6,y-d,x+6,y+d,fill="#b413b7",width=3)
        if errors:
            for i,p in enumerate(self.truth):
                if i not in self.pairs:
                    x,y = u+z*p["x"],v+z*p["y"]
                    radius = max(7,z*p.get("radius",22))
                    c.create_oval(x-radius,y-radius,x+radius,y+radius,outline="#df2d3e",width=3)


if __name__ == "__main__":
    root = tk.Tk()
    Viewer(root)
    root.mainloop()
