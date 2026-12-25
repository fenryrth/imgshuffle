import json
import os
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from itertools import islice
from pathlib import Path
from unittest.mock import patch

os.environ["SDL_VIDEODRIVER"] = "dummy"
import imgshuffle as app
from imgshuffle import pygame


class SlideshowTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        config = self.root / "config.json"
        config.write_text(json.dumps(dict(image_folder=folder.name, display_time=0.05)))
        self.cfg = app.load_config(config)
        pygame.display.init()
        self.addCleanup(pygame.quit)
        self.screen = pygame.display.set_mode((40, 40))
        for name, color in [("a.PNG", "red"), ("b.png", "blue")]:
            surface = pygame.Surface((20, 10))
            surface.fill(color)
            pygame.image.save(surface, str(self.root / name))

    def test_legacy_and_recursive(self):
        self.assertEqual(self.cfg["transition"], "fade")
        (self.root / "sub").mkdir()
        (self.root / "b.png").rename(self.root / "sub/b.png")
        self.assertEqual(len(app.image_paths(self.cfg)), 1)
        self.cfg["recursive"] = True
        self.assertEqual(len(app.image_paths(self.cfg)), 2)

    def test_shuffle(self):
        order = app.playlist([1, 2, 3], True)
        items = list(islice(order, 6))
        self.assertNotEqual(items[2], items[3])
        self.assertEqual(sorted(items), [1, 1, 2, 2, 3, 3])

    def test_corrupt(self):
        bad = self.root / "bad.png"
        bad.write_bytes(b"bad")
        failed = set()
        frame = app.next_frame(iter([bad, self.root / "a.PNG"]), failed, 2,
                               (40, 40), "green")
        self.assertEqual(failed, {bad})
        self.assertEqual(frame.get_at((20, 0)), pygame.Color("green"))
        self.assertEqual(frame.get_at((20, 20)), pygame.Color("red"))
        with self.assertRaises(ValueError):
            app.next_frame(iter([bad]), set(), 1, (40, 40), "black")

    def test_transitions(self):
        a, b = [app.prepare(p, (40, 40), "black")
                for p in sorted(app.image_paths(self.cfg))]
        app.draw(self.screen, a, b, "fade", 0.5)
        self.assertEqual(self.screen.get_at((20, 20)), pygame.Color("black"))
        app.draw(self.screen, a, b, "crossfade", 0.5)
        red, green, blue, _ = self.screen.get_at((20, 20))
        self.assertLessEqual(abs(red - blue), 2)
        self.assertGreater(red, 120)

    def test_escape_during_transition(self):
        original = app.draw
        def display(*args):
            original(*args)
            if args[3] == "crossfade":
                pygame.event.post(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_ESCAPE))

        for preload in [True, False]:
            self.cfg.update(preload=preload, transition="crossfade")
            with ThreadPoolExecutor(1) as pool, patch.object(app, "draw", side_effect=display), \
                    patch.object(app, "prepare", wraps=app.prepare) as prepare:
                app.slideshow(self.screen, self.cfg, pool)
                self.assertEqual(prepare.call_count, 2)

    def test_lost_first_flip_is_repainted_before_transition(self):
        self.cfg.update(shuffle=False, display_time=0.25, transition="crossfade")
        original = app.draw
        shown = []

        def simulate_startup(screen, current, upcoming, mode, progress):
            original(screen, current, upcoming, mode, progress)
            if not shown:
                screen.fill("black")  # Fullscreen switch discards the first flip.
            shown.append((mode, screen.get_at((20, 20))))
            if mode == "crossfade":
                pygame.event.post(pygame.event.Event(pygame.QUIT))

        pygame.event.clear()
        with ThreadPoolExecutor(1) as pool, patch.object(app, "draw", simulate_startup), \
                patch.object(app, "prepare", wraps=app.prepare) as prepare:
            app.slideshow(self.screen, self.cfg, pool)
        self.assertIn(("none", pygame.Color("red")), shown[:-1])
        self.assertEqual(prepare.call_count, 2)
