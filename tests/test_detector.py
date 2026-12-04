import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from PIL import Image
from p3_detector_ml import (DetectorML, as_contract, PlanoIlegibleError,
                            FormatoNoSoportadoError, ModeloNoDisponibleError)
from p3_detector_ml import detector as module
from p3_detector_ml.classifier import clasificar
from p3_detector_ml.geometry import tiles, suppress_global

class Array:
    def __init__(self, values): self.values = values
    def cpu(self): return self
    def tolist(self): return self.values

class FakeModel:
    def __init__(self, batches=None):
        self.batches = batches or [[]]
        self.calls = 0
    def predict(self, image, **kwargs):
        assert kwargs['device'] == 'cpu'
        assert image.size == (640, 640)
        batch = self.batches[min(self.calls, len(self.batches)-1)]
        self.calls += 1
        return [SimpleNamespace(boxes=SimpleNamespace(
            xyxy=Array([p[0] for p in batch]), conf=Array([p[1] for p in batch]),
            cls=Array([p[2] for p in batch])))]

class DetectorTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.image = self.root/'plan.png'
        Image.new('RGB', (640, 640), 'white').save(self.image)
    def tearDown(self): self.tmp.cleanup()

    def test_category_mapping_and_thresholds(self):
        self.assertEqual([clasificar(i) for i in range(3)], ['luminaria','enchufe','interruptor'])
        self.assertIsNone(clasificar(-1)); self.assertIsNone(clasificar(3))
        boxes = [([10,10,20,20], .35, 0), ([40,40,50,50], .35, 1),
                 ([70,70,80,80], .25, 2), ([100,100,110,110], .349, 0),
                 ([130,130,140,140], .249, 2)]
        with patch.object(module, '_create_model', return_value=FakeModel([boxes])):
            found = DetectorML().detectar(self.image)
        self.assertEqual([d['type'] for d in found], ['luminaria','enchufe','interruptor'])
        self.assertEqual(as_contract(found)[0], {'type':'luminaria','x':15.,'y':15.})
        self.assertEqual(set(found[0]), {'type','x','y','bbox','confidence'})

    def test_model_is_loaded_once_even_with_concurrent_calls(self):
        model = FakeModel()
        with patch.object(module, '_create_model', return_value=model) as factory:
            detector = DetectorML()
            with ThreadPoolExecutor(max_workers=4) as pool:
                results = list(pool.map(detector.detectar, [self.image]*4))
        self.assertEqual(results, [[],[],[],[]]); self.assertEqual(factory.call_count,1)
        self.assertEqual(model.calls,4)

    def test_singleton_contract_reuses_instance(self):
        with patch.object(module,'_default_detector',None), patch.object(module,'_create_model',return_value=FakeModel()) as factory:
            first=module.get_detector()
            self.assertEqual(module.detect(self.image),[])
            self.assertEqual(module.detect_details(self.image),[])
            self.assertIs(first,module.get_detector());self.assertEqual(factory.call_count,1)

    def test_overlapping_tiles_restore_coordinates_and_remove_duplicate(self):
        Image.new('RGB',(1200,640),'white').save(self.image)
        model=FakeModel([[([590,100,610,120],.8,2)], [([78,100,98,120],.8,2)], [([30,100,50,120],.8,2)]])
        with patch.object(module,'_create_model',return_value=model):
            found=DetectorML().detectar(self.image)
        self.assertEqual(len(found),1)
        self.assertEqual(found[0]['bbox'],[590.,100.,610.,120.])
        self.assertEqual((found[0]['x'],found[0]['y']),(600.,110.))

    def test_exclusive_coverage_including_last_tile(self):
        for width,height in [(1,1),(639,641),(1280,640),(1639,1615)]:
            regions=list(tiles(width,height))
            for x in [0.,width-0.001,*[i+.5 for i in range(0,width,37)]]:
                for y in [0.,height-0.001,*[i+.5 for i in range(0,height,41)]]:
                    if x<width and y<height:self.assertEqual(sum(t.owns(x,y) for t in regions),1)

    def test_global_nms_between_categories_and_nearby_distinct_symbols(self):
        entries=[{'bbox':[10,10,30,30],'confidence':.8,'type':'luminaria'},
                 {'bbox':[11,11,31,31],'confidence':.7,'type':'interruptor'},
                 {'bbox':[32,10,52,30],'confidence':.6,'type':'enchufe'}]
        self.assertEqual([p['type'] for p in suppress_global(entries)],['luminaria','enchufe'])

    def test_padding_does_not_emit_outside_image_and_boxes_are_clipped(self):
        Image.new('RGB',(40,40),'white').save(self.image)
        batch=[([-5,5,15,15],.8,0),([100,100,120,120],.8,1)]
        with patch.object(module,'_create_model',return_value=FakeModel([batch])):
            found=DetectorML().detectar(self.image)
        self.assertEqual(len(found),1); self.assertEqual(found[0]['bbox'],[0.,5.,15.,15.])
        self.assertEqual(found[0]['x'],7.5)

    def test_invalid_empty_missing_and_disguised_files(self):
        for content in [b'',b'not a png']:
            self.image.write_bytes(content)
            with self.assertRaises(PlanoIlegibleError):DetectorML().detectar(self.image)
        with self.assertRaises(PlanoIlegibleError):DetectorML().detectar(self.root/'missing.jpg')
        Image.new('RGB',(10,10)).save(self.image,format='JPEG')
        with self.assertRaises(FormatoNoSoportadoError):DetectorML().detectar(self.image)

    def test_pdf_dxf_and_animated_png_are_not_claimed_as_supported(self):
        for name in ['plan.pdf','plan.dxf']:
            with self.assertRaises(FormatoNoSoportadoError):DetectorML().detectar(self.root/name)
        Image.new('RGB',(10,10),'white').save(self.image,save_all=True,append_images=[Image.new('RGB',(10,10),'black')])
        with self.assertRaises(FormatoNoSoportadoError):DetectorML().detectar(self.image)

    def test_jpeg_and_transparent_png(self):
        jpg=self.root/'PLAN.JPG'; Image.new('RGB',(50,50),'white').save(jpg)
        self.assertEqual(module.read_image(jpg).size,(50,50))
        Image.new('RGBA',(40,40),(0,0,0,0)).save(self.image)
        self.assertEqual(module.read_image(self.image).getpixel((0,0)),(255,255,255))

    def test_missing_and_wrong_weights_never_call_loader(self):
        wrong=self.root/'wrong.pt';wrong.write_bytes(b'wrong model')
        with patch.object(module,'_create_model') as factory:
            for p in [wrong,self.root/'missing.pt']:
                with self.assertRaises(ModeloNoDisponibleError):DetectorML(p).detectar(self.image)
        factory.assert_not_called()

    def test_pixel_limit_prevents_large_decode(self):
        with patch.object(module,'MAX_IMAGE_PIXELS',10):
            with self.assertRaises(PlanoIlegibleError):module.read_image(self.image)

if __name__=='__main__':unittest.main()
