# imgShuffle

Turn a folder of photos into a fullscreen slideshow. imgShuffle fits each
image to the screen without cropping or stretching it. It can shuffle your
photos, include subfolders and crossfade between slides. Press **Esc** to exit.

## Install on Pop!_OS or Linux

You'll need Git and Conda. If you already have this repository and the
`imgshuffle` Conda environment, skip to step 2 in your updated project folder.

### 1. Download imgShuffle and create the environment

```bash
git clone https://github.com/fenryrth/imgshuffle.git
cd imgshuffle
conda env create -f environment.yml
```

### 2. Install the terminal command

Run this once from the project folder. No sudo is needed.

```bash
conda run -n imgshuffle python install_command.py
```

The script creates `~/.local/bin/imgshuffle`. It remembers the project folder
and the Python interpreter in your Conda environment. Keep both in place.
If you move either one, run the installer again.

### 3. Choose your photos

Open [config.json](config.json) in a text editor. Replace
`/path/to/images` with your photo directory, for example `~/Pictures`.
Save the file. The supplied configuration includes photos in subfolders.

### 4. Start the slideshow

From any directory, without activating Conda, run

```bash
imgshuffle
```

If your shell reports `command not found`, run the following and try again.

```bash
export PATH="$HOME/.local/bin:$PATH"
```

On Pop!_OS, signing out and back in usually adds that directory to your
PATH. If needed, add the export line to your shell startup file.

## Run without installing the terminal command

After setting your photo directory, run the following from the project folder.

```bash
conda run -n imgshuffle python imgshuffle.py
```

Alternatively, with Python 3.10 in a virtual environment, run

```bash
python -m pip install -r requirements.txt
python imgshuffle.py
```

## Settings

Existing two-key configurations work. Set `image_folder` to a directory
in config.json. Relative paths resolve from the project folder when using the launcher. The supplied example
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

## Maintenance

- To update, back up your edited `config.json` and run `git pull --ff-only` from the project folder on `main`.
- To remove just the terminal command, run `rm ~/.local/bin/imgshuffle`.
- To run the headless tests, use `conda run -n imgshuffle python -m unittest` in the project folder.
