# Rainy Day

Offline library for a USB drive. A native Windows program (Qt Quick), no browser and no web server.

## Download
**[Get the ready-made program for Windows](https://github.com/salahdinmouk-source/rainy-day/releases/latest)** (Windows 10 or 11, 64-bit)

1. Unzip the `Rainy Day` folder to a USB drive or your PC. For all the books, the drive needs 40 GB free and must be exFAT or NTFS.
2. Double-click `Get the books` and choose how much you want: 1.2, 14 or 37 GB. It needs the internet this once.
3. Double-click `Rainy Day`. From then on it works without internet, on any Windows PC you plug the drive into.

If Windows shows a blue "Windows protected your PC" box, choose More info, then Run anyway: the program is not signed.
Works without a doctor or a network, but does not replace either: when help can be reached, call it first.

## What is in this repository
    rainyday/core     the library without any window: books, search, ranking, manuals index, ML answers
    rainyday/reader   turns book pages into blocks, and draws PDF manuals
    rainyday/ui       the bridge to the window, picture sources, and qml/ with every screen
    tests             test_core, test_articles (no words lost), test_hands (clicks and typing, invisible), test_ask (needs LM Studio), test_search (scores 111 real questions), test_saved, test_pick and test_save_hands (saving and highlighting), shoot (pictures)
    tools             its own Python, the packing recipe, icon and font makers
    tools/make_words.py   rebuilds the word list for typing mistakes; run it after adding books
    build.cmd         makes dist\Rainy Day, which goes next to the "library" folder on the drive
    download          what the ready-made zip adds: "Get the books", the read-me and the licences
    tools/make_download.py   makes that zip, after build.cmd

## Building it yourself
The books and the Python it runs on are not in this repository.

1. Unpack the Windows embeddable package of Python 3.13 (64-bit) into `tools\python`, and add the lines `Lib\site-packages` and `..` to `python313._pth`.
2. Put the packages in: `py -3.13 -m pip install -r requirements.txt --target tools\python\Lib\site-packages`
3. Make a folder for the drive, for example `E:\Rainy Day`, with a `library` folder in it. The books are `.zim` files from https://library.kiwix.org. The exact list is in `old-browser-version\download-two-servers.py`: put that file in a folder named `app` next to `library` and run it to download them all (37 GB).
4. Make the PDF manuals searchable: `tools\python\python.exe tools\make_index.py "E:\Rainy Day"`
5. Run `build.cmd`, then copy what is in `dist\Rainy Day` next to `library`.

`old-browser-version` is the first version, which ran in a browser. It is only kept for reference.

## Working on it
Run from source: set RAINY_DAY_HOME to the drive folder, then `tools\python\python.exe main.py`.
Check a finished copy, also on another PC: `"Rainy Day.exe" --check report.txt`.

## The Morocco book
`morocco\` makes `morocco_en_2026-12.zim`. `fetch.py` gets the sources (33 open papers from PubMed Central, French Wikipedia pages), `plants.py` reads the plant tables, `facts.py` holds names and warnings, `doses.py` the European Medicines Agency amounts, `guides.py` the pages written by hand (emergency numbers, scorpion, snake, poisoning, how to prepare plants), `build.py <output.zim>` puts it together. Then copy it to `library\` and run `tools\make_words.py`.
Every plant that can poison must be in `DANGER`: its page leaves out how it is prepared, and it stays off the food and problem lists.
Test: `tests\test_search.py -v --morocco`.

## Licence
Free for anyone to use, change and share: MIT, see `LICENSE`. This covers the code in this repository. The parts it is built with keep their own licences (libzim: GPL, PyMuPDF: AGPL, Qt for Python: LGPL), so anyone who passes on a built copy has to follow those too. The books belong to their authors.
