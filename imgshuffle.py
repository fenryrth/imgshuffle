"""Fullscreen slideshow with one optional look-ahead frame."""
import json
import math
import random
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from time import monotonic

import pygame

FORMATS = {".png", ".jpg", ".jpeg", ".bmp", ".webp"}
DEFAULTS = dict(display_time=15, transition="fade", transition_duration=0.5,
                transition_fps=60, recursive=False, shuffle=True, preload=True,
                background_color="#000000")


def load_config(path="config.json"):
    with open(path, encoding="utf-8") as file:
        data = json.load(file)
    folder = data.get("image_folder") if isinstance(data, dict) else None
    if not isinstance(folder, str) or not folder.strip():
        raise ValueError("Set image_folder in config.json")
    cfg = DEFAULTS | data
    for key in ("recursive", "shuffle", "preload"):
        if type(cfg[key]) is not bool:
            raise ValueError(f"{key} must be true or false")
    for key in ("display_time", "transition_duration", "transition_fps"):
        value = cfg[key]
        if type(value) not in (int, float) or not math.isfinite(value) or value < 0:
            raise ValueError(f"Invalid {key}")
    if not cfg["display_time"] or not 1 <= cfg["transition_fps"] <= 240:
        raise ValueError("Use positive display_time and 1–240 transition_fps")
    if cfg["transition"] not in ("fade", "crossfade", "none"):
        raise ValueError("Choose fade, crossfade or none")
    cfg["background_color"] = pygame.Color(cfg["background_color"])
    return cfg


def image_paths(cfg):
    root = Path(cfg["image_folder"]).expanduser()
    if not root.is_dir():
        raise ValueError(f"Invalid image folder: {root}")
    entries = root.rglob("*") if cfg["recursive"] else root.iterdir()
    paths = [p for p in entries if p.suffix.lower() in FORMATS and p.is_file()]
    if not cfg["shuffle"]:
        paths.sort()
    return paths


def playlist(paths, shuffle):
    last = None
    while paths:
        if shuffle:
            random.shuffle(paths)
            if len(paths) > 1 and paths[0] == last:
                paths[0], paths[1] = paths[1], paths[0]
        for path in paths:
            last = path
            yield path


def prepare(path, size, background):
    # Only private software surfaces are touched by the worker.
    source = pygame.image.load(str(path))
    if source.get_bitsize() not in (24, 32) or source.get_colorkey():
        rgba = pygame.Surface(source.get_size(), pygame.SRCALPHA)
        rgba.blit(source, (0, 0))
        source = rgba
    w, h = source.get_size()
    factor = min(size[0] / w, size[1] / h)
    target = max(1, round(w * factor)), max(1, round(h * factor))
    scaled = pygame.transform.smoothscale(source, target)
    frame = pygame.Surface(size)
    frame.fill(background)
    frame.blit(scaled, scaled.get_rect(center=frame.get_rect().center))
    return frame


def next_frame(order, failed, count, size, background):
    for path in order:
        if path in failed:
            continue
        try:
            return prepare(path, size, background)
        except (OSError, pygame.error, ValueError) as error:
            print(f"Skipping {path}: {error}")
            failed.add(path)
            if len(failed) == count:
                break
    raise ValueError("No readable images found")


def draw(screen, current, upcoming, mode, progress):
    if mode == "crossfade":
        screen.blit(current, (0, 0))
        upcoming.set_alpha(round(255 * progress))
        screen.blit(upcoming, (0, 0))
        upcoming.set_alpha(None)
    elif mode == "fade":
        screen.fill("black")
        frame = current if progress < 0.5 else upcoming
        frame.set_alpha(round(255 * abs(2 * progress - 1)))
        screen.blit(frame, (0, 0))
        frame.set_alpha(None)
    else:
        screen.blit(current, (0, 0))
    pygame.display.flip()


def slideshow(screen, cfg, pool):
    paths = image_paths(cfg)
    order = playlist(paths, cfg["shuffle"])
    failed = set()
    args = order, failed, len(paths), screen.get_size(), cfg["background_color"]
    mode = cfg["transition"]
    duration = cfg["transition_duration"] if mode != "none" else 0
    current = None
    refresh = ()
    deadline = 0
    while True:
        if current is not None and not cfg["preload"]:
            if not wait_until(screen, current, deadline, refresh=refresh):
                return
            refresh = ()
        pending = pool.submit(next_frame, *args)
        if not wait_until(screen, current, deadline, pending, refresh):
            return
        refresh = ()
        upcoming = pending.result()
        if current is not None and duration:
            start = monotonic()
            while (elapsed := monotonic() - start) < duration:
                draw(screen, current, upcoming, mode, elapsed / duration)
                tick = min(duration, elapsed + 1 / cfg["transition_fps"])
                if not wait_until(screen, None, start + tick):
                    return
        draw(screen, upcoming, None, "none", 0)
        shown = monotonic()
        if current is None:
            # Some fullscreen backends lose the first flip while switching modes.
            refresh = (shown + 0.1, shown + 0.5)
        current = upcoming
        deadline = shown + cfg["display_time"]
        if len(paths) - len(failed) == 1:
            wait_until(screen, current, math.inf, refresh=refresh)
            return


def wait_until(screen, current, deadline, pending=None, refresh=()):
    """Sleep until both the display interval and any pending load finish."""
    while True:
        now = monotonic()
        remaining = deadline - now
        if remaining <= 0:
            if pending is None or pending.done():
                return True
            remaining = 0.02
        if refresh:
            if now >= refresh[0]:
                draw(screen, current, None, "none", 0)
                refresh = refresh[1:]
                continue
            remaining = min(remaining, refresh[0] - now)
        timeout = max(1, math.ceil(min(remaining, 3600) * 1000))
        first = pygame.event.wait(timeout)
        for event in [first, *pygame.event.get()]:
            if event.type == pygame.QUIT or (
                event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE
            ):
                return False
            if current is not None and event.type in (
                pygame.WINDOWEXPOSED, pygame.WINDOWRESTORED, pygame.WINDOWSHOWN,
                pygame.WINDOWFOCUSGAINED, pygame.WINDOWSIZECHANGED
            ):
                draw(screen, current, None, "none", 0)


def main():
    try:
        cfg = load_config()
        pygame.display.init()
        screen = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
        pygame.mouse.set_visible(False)
        with ThreadPoolExecutor(max_workers=1) as pool:
            slideshow(screen, cfg, pool)
    except (OSError, ValueError, TypeError, pygame.error) as error:
        raise SystemExit(f"imgShuffle: {error}") from error
    finally:
        pygame.quit()


if __name__ == "__main__":
    main()
