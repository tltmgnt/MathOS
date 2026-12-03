import unittest
from io import BytesIO
from types import SimpleNamespace
from unittest.mock import patch

from remetheon import workspace_ocr as ocr


class OCRTests(unittest.TestCase):
    def test_upload_size_and_type(self):
        for data, kind in ((b"", "image/png"), (b"x" * (ocr.MAX_IMAGE + 1), "image/png"),
                           (b"x", "image/svg+xml")):
            with self.assertRaises(ValueError):
                ocr.recognize(data, kind)

    def test_decoding_and_confirmation(self):
        from PIL import Image
        image = BytesIO()
        from PIL.PngImagePlugin import PngInfo
        metadata = PngInfo()
        metadata.add_text("learner", "private fixture")
        Image.new("RGB", (100, 40), "white").save(image, format="PNG", pnginfo=metadata)
        with patch.object(ocr.Path, "is_file", return_value=True), \
             patch.object(ocr.os, "access", return_value=True), \
             patch.object(ocr.subprocess, "run", return_value=SimpleNamespace(stdout=b"2x + 5 = 13\n")) as run:
            result = ocr.recognize(image.getvalue(), "image/png")
        self.assertEqual(result["text"], "2x + 5 = 13")
        self.assertTrue(result["confirmation_required"])
        self.assertEqual(result["verification_status"], "unverified")
        self.assertEqual(run.call_args.args[0][:3], [ocr.TESSERACT, "stdin", "stdout"])
        with Image.open(BytesIO(run.call_args.kwargs["input"])) as pixels:
            self.assertEqual(pixels.mode, "L")
            self.assertEqual(pixels.size, (100, 40))
            self.assertNotIn("learner", pixels.info)

    def test_invalid_image_and_dimension(self):
        from PIL import Image
        image = BytesIO()
        Image.new("L", (3001, 1)).save(image, format="PNG")
        with patch.object(ocr.Path, "is_file", return_value=True), \
             patch.object(ocr.os, "access", return_value=True), \
             patch.object(ocr.subprocess, "run") as run:
            for raw in (b"not an image", image.getvalue()):
                with self.assertRaises(ValueError):
                    ocr.recognize(raw, "image/png")
            run.assert_not_called()


if __name__ == "__main__":
    unittest.main()
