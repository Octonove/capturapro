"""Pruebas del editor con imágenes sintéticas, sin ventanas ni portapapeles."""

from types import SimpleNamespace
from unittest.mock import Mock, patch

from PIL import Image

from capturapro.editor import Annotation, EditorWindow, render_annotations


def test_tapar_datos_cubre_otras_anotaciones_y_respeta_el_exterior():
    original = Image.new("RGB", (20, 20), "white")
    marcas = [
        Annotation("line", "#ff0000", 2, [(5, 6), (9, 6)]),
        Annotation("redact", "#ffffff", 1, [(10.5, 12.5), (3.5, 4.5)]),
        Annotation("highlight", "#ffff00", 1, [(5, 6), (9, 6)]),
    ]
    salida = render_annotations(original, marcas)
    assert salida.crop((3, 4, 12, 14)).getbbox() is None
    assert salida.getpixel((19, 19)) == (255, 255, 255)
    assert original.getpixel((6, 6)) == (255, 255, 255)


def test_tapar_datos_deshacer_y_rehacer_fuera_del_lienzo():
    editor = EditorWindow.__new__(EditorWindow)
    editor.image = Image.new("RGB", (10, 10), "white")
    editor.annotations = []
    editor.redo_stack = []
    editor._redraw = lambda: None
    editor._commit(Annotation("redact", "red", 1, [(-5, -2), (20, 20)]))
    assert editor._flatten().getbbox() is None
    editor.undo()
    assert editor._flatten().tobytes() == editor.image.tobytes()
    editor.redo()
    assert editor._flatten().getbbox() is None


def test_tapar_datos_al_guardar_y_copiar(tmp_path):
    editor = EditorWindow.__new__(EditorWindow)
    editor.image = Image.new("RGB", (40, 40), "white")
    editor.annotations = [Annotation("redact", "red", 1, [(8, 8), (31, 31)])]
    editor.config = SimpleNamespace(image_format="png", images_dir=str(tmp_path), jpg_quality=90)
    editor._text_entry = editor.win = None
    editor.suggested_name = "prueba"
    editor.status = Mock()
    for ext in ("png", "jpg"):
        path = str(tmp_path / f"prueba.{ext}")
        with patch("capturapro.editor.filedialog.asksaveasfilename", return_value=path):
            editor.save()
        with Image.open(path) as salida:
            assert salida.getpixel((20, 20)) == (0, 0, 0)
    with patch("capturapro.editor.copy_image", return_value=True) as copiar:
        editor.copy()
    assert copiar.call_args.args[0].getpixel((20, 20)) == (0, 0, 0)
