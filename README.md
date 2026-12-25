# imgShuffle

This project is a simple screensaver built using the PyGame library. It displays a random sequence of images from a specified folder, fitting them to the screen while preserving their aspect ratios. The screensaver features fade transitions between images and hides the mouse cursor when active.

## Features

- Displays images from a user-specified folder.
- Scales images to fit the screen while maintaining the aspect ratio.
- Randomly shuffles images each time the screensaver starts.
- Implements fade transitions between images.
- Hides the mouse cursor during operation.
- Exits immediately on pressing the `Esc` key.


## Installation using conda

```bash
git clone --branch v2 https://github.com/fenryrth/imgshuffle.git
cd imgshuffle/
conda env create -f environment.yml
conda activate imgshuffle
```

### The manual way

```bash
conda create -n imgshuffle python=3.10
conda activate imgshuffle
git clone --branch v2 https://github.com/fenryrth/imgshuffle.git
cd imgshuffle/
pip install -r requirements.txt
```
## Edit config
You need to edit the `config.json` file before you can run the program.
Change the path to your preferred image folder.
You can also edit how long each image is shown on your screen. The default is 15 seconds.

## Run imgShuffle
```bash
python imgshuffle.py

```

## v2 settings

Existing two-key configurations work. Set `image_folder` to a directory
and launch from the directory containing config.json. The supplied example
enables recursive scanning and a 1.5-second crossfade. Omitted options use
the defaults below.

| Key | Default | Meaning |
| --- | --- | --- |
| display_time | 15 | Seconds per still image, excluding the transition |
| transition | "fade" | "fade" through black, "crossfade" between images, or "none" |
| transition_duration | 0.5 | Total seconds per transition, zero disables it |
| transition_fps | 60 | Target frames per second during transitions (1–240) |
| recursive | false | Include subfolders |
| shuffle | true | Reshuffle each pass or use sorted paths when false |
| preload | true | Prepare the next image during the current slide |
| background_color | "#000000" | Color behind transparent pixels and around the image |

The playlist stores paths. A single worker decodes and scales one image
at a time. Memory also includes temporary decoding and scaling buffers.
Unreadable files are skipped until restart. With one usable image the
display stays still. Press Esc to exit. If a file is still loading,
shutdown waits for the worker to finish.

Run the headless tests with `python -m unittest`.

## Terminal command on Pop!_OS / Linux

From the repository, install once with your existing Conda environment:

```bash
conda run -n imgshuffle python install_command.py
```

Run `imgshuffle` from any directory. The launcher in `~/.local/bin`
uses the selected Python interpreter and the repository's config.json.
Keep both the checkout and environment. Repeat installation if either moves.

If the command is missing, run `export PATH="$HOME/.local/bin:$PATH"`
for this session. For future sessions, log out and back in on Pop!_OS
or add that line to your shell startup file.

To uninstall the launcher, run `rm ~/.local/bin/imgshuffle`.
