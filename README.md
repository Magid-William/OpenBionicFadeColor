<img width="248" height="37" alt="image" src="https://github.com/user-attachments/assets/48058b2b-5749-4fcd-b016-082de2f518e9" />

---

Open**Bio**nicFad*e* is a font for English text.  
It shows silent letters in a pale color.  
It bolds a fixation-point prefix of each word, following the length-dependent
curve OpenBionic uses by default (text-vide `fixationPoint = 3` — 1 letter for
words of 1–3 letters, about half the word beyond that, always leaving at
least one letter plain except single-letter words; words longer than 49
letters bold the first 25; see the [source table](https://github.com/Gumball12/text-vide/blob/main/HOW.md)).  
Copy and search give the exact text that you type.  

Letter widths do not change.  

## OpenBionicFadeColor (tricolor)

**OpenBionicFadeColor** is the tricolor variant in this repository:
instead of bolding the fixation prefix, it colors each part of a word
differently. For example, "home" shapes to `h.bionic o.bionic m.rest
e.dim` — the prefix in CPAL entry 0, the rest of the word in entry 1,
silent letters in entry 2. Baked palettes are dark
(255,255,255 at 1.0 / 0.8 / 0.7) and light (30,30,30 at the same
alphas); on the web each entry can be recolored with
`@font-palette-values` (see `specimen/color.html`, which includes live
color pickers for all three parts). Build it with:

```sh
python -m pipeline build --profile color        # desktop TTF
python -m pipeline build --profile color_web    # web TTF + WOFF2
python -m pipeline build --profile color --weight All
```

![OpenBionicFadeColor in dark mode](assets/openbionicfade-color-dark.jpg)

![OpenBionicFadeColor in light mode](assets/openbionicfade-color-light.jpg)

![OpenBionicFade in light mode](assets/openbionicfade-light.jpg)

## Table of contents

- [Why](#why)
- [Variance](#variance)
- [Installation](#installation)
- [Acknowledgment](#acknowledgment)
- [License](#license)

# Why

Some letters have no sound.  
The letter `k` has no sound in "knight".  
The letter `g` has no sound in "sign".  
The letter `e` has no sound at the end of "virtue".  

A reader must know the sound of each word.  
Pale silent letters help the reader.  
Bold opening letters show the start of a word.  
The reader finds the start of each word fast.  

The font uses OpenType rules.  
The browser or the editor applies the rules.  
No JavaScript is necessary.  
The text stays normal text.  
You can copy the text and paste the text.  
You get the exact words that you typed.  

# Variance

The font has six settings.  
Settings `1` to `4` use a light background.  
Settings `5` and `6` use a dark background.

## 1. OpenBionicFade, light

Silent letters are pale.  
A fixation-point prefix of each word is bold (see the curve above).

![OpenBionicFade in light mode](assets/openbionicfade-light.jpg)

## 2. Fade only, light

Silent letters are pale.  
No letter is bold.

![Fade only in light mode](assets/openbionicfade-fade-light.jpg)

## 3. Fast only, light

A fixation-point prefix of each word is bold (see the curve above).  
Silent letters have the normal color.

![Fast only in light mode](assets/openbionicfade-fast-light.jpg)

## 4. Base, light

No effect is active.  
The text has the normal color and weight.

![Base font in light mode](assets/openbionicfade-base-light.jpg)

## 5. OpenBionicFade, dark

Silent letters are pale.  
A fixation-point prefix of each word is bold (see the curve above).  
The colors are correct on a dark background.

![OpenBionicFade in dark mode](assets/openbionicfade-dark.jpg)

## 6. Base, dark

No effect is active.  
The colors are correct on a dark background.

![Base font in dark mode](assets/openbionicfade-base-dark.jpg)

## Weights

Every setting also comes in nine weights, Thin (100) to Black (900),
with the same fade and fixation treatment at each weight.
The fixation prefix is drawn from the Geist master 300 heavier than
the base weight, so its contrast narrows toward Black; at Black there
is no heavier master, so the prefix looks the same as the rest of the
word (the fade still applies).

![All nine weights with fade and fixation](assets/openbionicfade-weights.png)

# Installation

## For a web page

1. Copy `OpenBionicFade-web.ttf` to your web server.
   For a different base weight, copy that weight's file instead
   (for example `OpenBionicFade-web-Light.ttf`).
2. Copy `build/fonts/OFL.txt` to your web server.
3. Add this code to your CSS:

```css
@font-face {
    font-family: 'OpenBionicFade';
    src: url('OpenBionicFade-web.ttf') format('truetype');
    font-display: swap;
    font-weight: 400;
}

/* One @font-face per weight you ship, all under the same family name,
   so CSS font-weight selects the base weight. Weights: Thin 100,
   ExtraLight 200, Light 300, Regular 400, Medium 500, SemiBold 600,
   Bold 700, ExtraBold 800, Black 900. For example: */
@font-face {
    font-family: 'OpenBionicFade';
    src: url('OpenBionicFade-web-Light.ttf') format('truetype');
    font-display: swap;
    font-weight: 300;
}

@font-palette-values --openbionicfade-light {
    font-family: 'OpenBionicFade';
    base-palette: 0;
    override-colors: 0 rgb(30 30 30 / 0.45);
}

@font-palette-values --openbionicfade-dark {
    font-family: 'OpenBionicFade';
    base-palette: 0;
    override-colors: 0 rgb(224 224 224 / 0.45);
}

body {
    font-family: 'OpenBionicFade', sans-serif;
    font-palette: --openbionicfade-light;
    font-feature-settings: "calt" 1, "prop" 1, "kern" 1, "locl" 1, "liga" 0, "clig" 0;
}
```

4. Use the dark palette value on dark backgrounds.

Notes:

- `"calt" 1` turns on the silent-letter fade.
- `"prop" 1` turns on the proportional bolding (fixation-point prefix of each word).
- `"fast" 1` turns on first-letter-only bolding instead.
- Do not turn on both `"prop"` and `"fast"` (proportional wins).
- Set a value to `0` to turn off that effect.

## For a desktop computer

1. Download one font file from the `build/fonts` folder.
   - `OpenBionicFade.ttf` gives both effects.
   - `OpenBionicFadeFadeOnly.ttf` gives pale silent letters only.
   - `OpenBionicFadeFastOnly.ttf` gives proportional bolding only.
   - Every file above also comes in weights Thin, ExtraLight, Light,
     Medium, SemiBold, Bold, ExtraBold, and Black, with `-<Weight>`
     inserted before the extension (for example
     `OpenBionicFade-Light.ttf`). Install the weights you want; they
     group as one family with several styles.

The fixation prefix is drawn from the Geist master 300 heavier than the
base weight (Regular pairs with Bold), so the contrast stays similar at
every weight. Black (900) has no heavier master, so at Black the
fixation prefix looks the same as the rest of the word.
2. Install the font file with your operating system:
   - Windows: right-click the file. Select "Install".
   - macOS: open the file. Select "Install Font".
   - Linux: copy the file to `~/.local/share/fonts`. Run `fc-cache -f`.
3. Select the font in your editor.

Desktop apps use the `calt` feature for both effects (proportional  
bolding is built into `calt` there).  
Web pages can instead choose between the separate `prop` (proportional)  
and `fast` (first letter only) features.  

## To build from source

You need Python 3.12 or later.  
You need the `fontTools` package.

1. Clone this repository.
2. Download Geist from the Geist project. See Acknowledgment.
3. Put the Geist `<Weight>.ttf` files you need in the `build/fonts`
   folder (the release zip contains all nine weights; a build at weight
   W also needs the Geist master 300 heavier, capped at Black).
4. Set the `PYTHONPATH` variable to `src`:
   - Windows PowerShell: `$env:PYTHONPATH='src'`
   - Linux and macOS: `export PYTHONPATH=src`
5. Run one command:

```sh
python -m pipeline build --profile web
```

Profiles:

- `web` builds `OpenBionicFade-web.ttf` for web pages.
- `desktop` builds `OpenBionicFade.ttf` for desktop computers.
- `fade_only` builds `OpenBionicFadeFadeOnly.ttf`.
- `fast_only` builds `OpenBionicFadeFastOnly.ttf`.
- `color` builds `OpenBionicFadeColor.ttf` (tricolor, desktop).
- `color_web` builds `OpenBionicFadeColor-web.ttf` (tricolor, web).

Add `--weight <Weight>` to build at a different base weight
(`Thin`, `ExtraLight`, `Light`, `Regular`, `Medium`, `SemiBold`,
`Bold`, `ExtraBold`, `Black`; default `Regular`), or `--weight All`
to build every weight. Regular keeps the filenames above; other
weights insert `-<Weight>` before the extension, for example
`OpenBionicFade-web-Light.ttf`.

## Generate markdown or SVG

With the web font built, render any text in markdown (`**bold**` fixation
prefixes, `*faded*` silent letters) or as a standalone SVG made of font
outlines:

```sh
python -m pipeline generate "the quick brown fox"            # markdown
python -m pipeline generate --format svg -o fox.svg "the quick brown fox"
```

With `--format both`, markdown goes to stdout and SVG to the `-o` file.
With no text argument, the specimen pangram is generated.

To see the specimen page, run `python start_server.py`.  
Open `http://localhost:8080/specimen/index.html` in your browser.

# Acknowledgment

OpenBionicFade uses two projects as masters and data sources.

- Geist font — the base typeface for OpenBionicFade.  
  Base and fixation outlines come from the Geist static weights.  
  Project: https://github.com/vercel/geist-font
- CMUdict — the pronunciation dictionary of Carnegie Mellon University.  
  The dictionary file is in `data/cmudict-0.7b.txt`.  
  Project: https://github.com/cmusphinx/cmudict  
  Dictionary page: https://www.speech.cs.cmu.edu/cmu_lex/0.7b/
- SIL International — the author of the Open Font License.  
  License text: https://openfontlicense.org  
- OpenBionic — an open project with the same reading idea.  
  OpenBionicFade takes the idea only.  
  OpenBionicFade does not copy code or font files from OpenBionic.  
  Project: https://github.com/qwerzl/OpenBionic  

Bionic Reading is a trademark of its owner.  
This project has no connection with that owner.  
This project does not use the Bionic Reading font or method.  

# License

This repository has three licenses.  
Each file set has its own license.  

- Code and specimen pages: MIT License. See the `LICENSE` file.  
- Font files in `build/fonts`: SIL Open Font License, Version 1.1.  
  See `licenses/OFL.txt`.  
  The license permits use and modification of the font.  
  The license requires a new name for a modified font.  
- Dictionary data in `data/cmudict-0.7b.txt`: CMUdict license from  
  Carnegie Mellon University. See `licenses/CMUdict-LICENSE.txt`.  

You can use, study, modify, and share this project.
You must keep the license texts with the files.
