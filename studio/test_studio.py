"""Local checks. No SSH target, model weights or CUDA required."""
import json
import unittest
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from studio import worker


class MacTests(unittest.TestCase):
    def test_unresolved_ssh_host(self):
        from studio import mac
        with patch.object(mac.subprocess, "run") as run:
            run.return_value.returncode = 255
            run.return_value.stderr = b"ssh: Could not resolve hostname magic-gpu"
            with self.assertRaises(mac.HTTPException) as error:
                mac.check()
            self.assertEqual(error.exception.status_code, 503)
            self.assertIn("~/.ssh/config", error.exception.detail)
            self.assertEqual(run.call_args.kwargs["input"], b"")

    def test_upload(self):
        from studio import mac
        clip, image = mac.VIDEO.read_bytes(), mac.CLOTH.read_bytes()
        with patch.object(mac, "run_worker", return_value=clip) as send:
            response = mac.render(mac.UploadFile(BytesIO(clip), size=len(clip)),
                                  mac.UploadFile(BytesIO(image), size=len(image)),
                                  "upper_body", 2, "áo", "cloud")
            self.assertFalse(send.call_args.kwargs["local"])
            header, body = send.call_args.args[0].split(b"\n", 1)
            self.assertEqual(json.loads(header)["video_bytes"], len(clip))
            self.assertEqual(body, clip + image)
            self.assertEqual(response.body, clip)
            with self.assertRaises(mac.HTTPException):
                mac.render(None, None, "dresses", 2, "", "cloud")
            send.assert_called_once()

    def test_local_never_uses_ssh(self):
        from studio import mac
        with patch.object(mac.subprocess, "run") as run:
            run.return_value.returncode = 0
            run.return_value.stdout = mac.VIDEO.read_bytes()
            mac.render(None, None, "upper_body", 1, "", "mac")
            self.assertEqual(run.call_args.args[0], [mac.sys.executable, str(mac.ROOT / "studio/worker.py"), "--mac"])
            for video, category, seconds in [(object(), "upper_body", 1), (None, "lower_body", 1), (None, "upper_body", 2)]:
                with self.assertRaises(mac.HTTPException) as error:
                    mac.render(video, None, category, seconds, "", "mac")
                self.assertEqual(error.exception.status_code, 400)
            run.assert_called_once()


class VideoTests(unittest.TestCase):
    def test_local_custom_top(self):
        from PIL import Image
        with TemporaryDirectory() as work:
            streams, length, cloth, line, caption = worker.prepare(
                Path(work), dict(seconds=1, category="upper_body", description="red"),
                b"", (worker.GARMENTS / "cloth/01430_00.jpg").read_bytes(), mac=True)
            self.assertEqual((length, caption), (8, "red"))
            for stream in streams:
                self.assertEqual(len(stream), 9)
                self.assertEqual(stream[0].shape, (256, 192, 3))
            with Image.open(cloth) as shirt, Image.open(line) as outline:
                self.assertEqual(shirt.size, outline.size)
                self.assertEqual(outline.getextrema(), (0, 255))

    def test_demo(self):
        import numpy as np
        with TemporaryDirectory() as work:
            for seconds in [1, 2, 4]:
                streams, length, cloth, line, caption = worker.prepare(
                    Path(work), dict(seconds=seconds, category="upper_body", description=""), b"", b"")
                self.assertEqual(length, 16 * seconds)
                for stream in streams:
                    self.assertEqual(len(stream), length + 1)
                    self.assertEqual(stream[0].shape, (512, 384, 3))
                    np.testing.assert_array_equal(stream[-1], stream[-2])
                self.assertTrue(Path(cloth).exists() and Path(line).exists() and caption)
