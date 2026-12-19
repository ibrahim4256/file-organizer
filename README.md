# File Organizer

A small desktop tool that tidies a messy folder in one click. Pick a folder, press **Organize**, and every loose file in it moves into a category subfolder named after its type: Images, Videos, Documents, Audio, Archives, Programs, and Others.

![File Organizer window](screenshot.png)

## What it does

- Scans the top level of the folder you choose.
- Moves each file into a subfolder that matches its extension.
- Shows the result: how many files moved, and where each one went.
- Keeps a **Undo** button that puts the last operation back exactly as it was.

Everything happens inside the folder you pick. No files are moved anywhere else, and no settings or history files are written to disk.

## Requirements

- Python 3.8 or newer.
- Tkinter, which ships with Python on Windows and macOS.

On Debian/Ubuntu, Tkinter is a separate package:

```bash
sudo apt install python3-tk
```

There are no third-party dependencies, so there is nothing to install with pip.

## Run it

```bash
git clone https://github.com/<your-username>/file-organizer.git
cd file-organizer
python file_organizer.py
```

## Categories

| Category    | Extensions                                              |
| ----------- | ------------------------------------------------------- |
| `Images`    | jpg, jpeg, png, gif, webp, bmp, svg                      |
| `Videos`    | mp4, mkv, mov, avi, webm                                 |
| `Documents` | pdf, docx, doc, txt, xlsx, pptx, csv                     |
| `Audio`     | mp3, wav, m4a, flac, ogg                                 |
| `Archives`  | zip, rar, 7z, tar, gz                                    |
| `Programs`  | exe, msi, apk, deb, dmg                                  |
| `Others`    | anything else, including files with no extension         |

Extension matching ignores case, so `PHOTO.JPG` lands in `Images` just like `photo.jpg`.

## How files are handled

- **Subfolders are never touched.** The tool only looks at files sitting directly in the folder you chose. Existing folders such as `Images` or `Docs` keep their contents, and new files are added to an existing category folder if one is already there.
- **Hidden files are skipped.** Anything whose name starts with a dot (`.DS_Store`, `.gitignore`) stays where it is.
- **Nothing is overwritten.** If the destination already has a file with the same name, the incoming file is saved as `name (1).ext`, then `name (2).ext`, and so on. Compound extensions stay together, so `backup.tar.gz` becomes `backup.tar (1).gz`.
- **Files with unusual names are fine.** Spaces, unicode, and long names are all kept as they are.

## Undo

Every Organize run is recorded in memory. Press **Undo** to move those files back to the folder and to their original names. If the original name is taken by then, the restored file gets the same `name (1).ext` treatment instead of overwriting anything. Category folders the tool created are removed again if they end up empty, while folders that were already there stay.

Pressing Undo again undoes the run before that one, and the button greys out when there is nothing left to undo.

The history lives only while the app is open, so closing the window ends the undo chain. That is deliberate: the tool never writes a hidden journal file into your folder.

## Notes

- Files are moved, not copied, so make sure the folder is one you mean to reorganize. Undo covers a mistake made in the same session.
- Very large folders can freeze the window for a moment while the moves run; the work itself is quick because moves stay on the same disk.
- Symlinks are moved as links, and a link that points at a folder is treated as a folder and left alone.

## License

MIT. See [LICENSE](LICENSE).
