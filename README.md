# Linaje

[Español](LEEME.md)

A DNA test for your files. It finds what you have copied, tells you which copy came from which, and what you would lose
by deleting each one. Then, if you want, it sends the extra ones to the trash. It is a terminal program for Linux, Mac
and Windows, in English and Spanish. *Linaje* is Spanish for lineage.

![Linaje's screen with what it found in a sample home folder](imagenes/terminal-en.png)

A duplicate finder finds identical files. Linaje also compares the ones that changed: the Word file called "final" and
the one called "final 2", a project folder and its backup from March. It reads what they say, looks at the dates, the
git history and what Word writes inside, and builds the family tree.

## Install

Linux or Mac:

```
curl -fsSL https://raw.githubusercontent.com/httiviz/linaje/main/instalar.sh | sh
```

Windows 10 or 11, in PowerShell, no administrator needed:

```
irm https://raw.githubusercontent.com/httiviz/linaje/main/instalar.ps1 | iex
```

You can also download the file for your system from the [releases page](https://github.com/httiviz/linaje/releases/latest)
and put it anywhere: it is a single file and needs nothing else.

| System | File | Needs |
|---|---|---|
| Windows 10 and 11 | `linaje-windows-x86_64.zip` | 64 bits |
| Mac | `linaje-macos-arm64.tar.gz` | An Apple processor (M1 or newer) and macOS 15 or newer |
| Linux | `linaje-linux-x86_64.tar.gz` or `linaje-linux-arm64.tar.gz` | Ubuntu 22.04, Debian 12 or newer |

The program is not signed. If you download it with a browser, Windows may ask before opening it: choose "More info" and
"Run anyway". Mac blocks it until you run `xattr -d com.apple.quarantine linaje` in its folder. With the commands above
neither of them asks. `SHA256SUMS.txt`, next to the files, lets you check that the download is intact.

## Use it

Type `linaje`. The arrows, enter to choose and esc to go back are enough; the mouse works too.

1. Choose where to look: everything of yours or just one part, such as photos or Downloads. Looking changes nothing.
2. You see what is repeated, largest first.
3. At the top is "Clean up everything identical", which leaves one copy of each thing. To go one by one, enter a group:
   it says why each copy is extra or not, and there you choose what to do.

It always asks before moving anything. Things go to the trash: on Linux and Windows you can undo it from the start
screen, and on Mac you restore them from the trash itself.

On the start screen you can also type what you are looking for ("photos", "downloads" or a path) and the list gets
shorter. In the results, space marks several groups to clean them up together, and `/` searches by name.

Everything can also be asked for with a command:

```
linaje all                           the whole home folder
linaje documents downloads           only documents, only in Downloads
linaje photos ~/Pictures             also finds the same photo at another size
linaje project "project copy"        compares copies you already know
linaje merge project "project copy" --into together
linaje clean documents               asks copy by copy
linaje tidy downloads                loose files, into folders by type
linaje undo                          puts back the last thing that was moved
```

`linaje --help` shows the rest. If a name has spaces, put it in quotes.

## Language

It starts in the language of your system: Spanish if it is in Spanish, English otherwise. To change it, choose
"Español" on the start screen, or `linaje --lang es` and `linaje --lang en`. It is remembered. Commands are
understood in both languages.

## The report

![The report for two copies of a folder](imagenes/informe-en.png)

With `v`, or with `--html report.html`, you get a page that opens offline. Each column is a copy and each band is files.
What glows yellow exists in one place only and is lost if you delete that copy. Orange is an old version. Grey is
repeated.

The report for folders shows file names, not what they say. The one for loose files does show lines: check it before
sharing it.

## What it touches

Searching and comparing only read. To move something it always asks first, and also:

- Nothing is deleted for good. Copies go to the system trash and `linaje undo` brings them back. On Mac you restore them
  from the trash itself. If a drive has no recycle bin, like a USB stick on Windows, it touches nothing and says so.
- Before moving a copy it compares it again. If anything changed since the search, it stays where it is.
- It never overwrites a file. If the name is taken, it uses another one.
- It won't tidy a project folder or one where a program lives.
- It does not connect to the internet. Files that are only in the cloud (OneDrive, iCloud) are not downloaded: it counts
  them among what it could not read.

## How it knows which one is newer

It gathers evidence, from strongest to weakest:

1. Git: if a version is in the history of the other copy, it is older.
2. What the program that saved the file wrote inside: Word's revision and date, a photo's size and camera data.
3. The dates. The oldest one with that content, in any copy, is the one that counts.
4. The content: the version that has everything the other one has, plus something.

When that is not enough it says "probably" or "I can't tell which came first", and asks you to look at those files. An
older version is not always extra, either: if it was edited after the copies split, it holds work the other never saw.

## What it does not do

- It skips `node_modules`, `.next`, Python environments and other folders that are created again automatically. It says so.
- It does not read the text of a scanned PDF: there it only knows whether two files are identical.
- In Word and Excel it compares text, formulas and images. Not the formatting.
- It compares up to 60 copies at a time.

## Change it

It is written in [Blood](https://github.com/anomalyco/blood) 0.0.26, a language that is still in preview. The code and
its comments are in Spanish.

```
blood pkg fetch
blood load .
blood build --opt 1 linaje.main -o linaje
blood test
python3 -m pip install pillow pyte    # on Windows, also pywinpty
python3 pruebas/todas.py
```

Build with `--opt 1`: with more, this version of the compiler can generate wrong code.

The English texts are in `idiomas/ingles.txt`. The `ingles/` folder is generated from there and from the Spanish code,
and is not edited by hand. After changing a text, a `.blood` file or `web/informe.html`:

```
python3 herramientas/generar.py
```

If something is left untranslated, it says what and generates nothing.

## License

MIT. The report uses Alegreya Sans, a free font. `LICENCIAS-DE-TERCEROS.txt` has the licenses of everything inside the
program.
