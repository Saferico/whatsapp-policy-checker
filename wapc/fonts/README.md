# Font

`DejaVuSans-subset.ttf` is a subset of DejaVu Sans 2.37, cut down to the ranges the
report needs: Latin (including the Turkish letters), Arabic, Arabic Presentation
Forms A and B, punctuation and currency symbols. It is 128 KB instead of 757 KB, and
it is the only font the PDF writer embeds, so a report looks the same in all seven
languages the tool speaks.

The subset was made once, with fontTools:

```sh
python3 -m fontTools.subset /usr/share/fonts/truetype/dejavu/DejaVuSans.ttf \
  --unicodes='U+0020-024F,U+02BB-02BC,U+02C6,U+02DA,U+02DC,U+0300-036F,U+0600-06FF,U+0750-077F,U+08A0-08FF,U+200C-200F,U+2010-2027,U+2030-205E,U+20A0-20CF,U+2100-214F,U+2190-2199,U+25A0-25FF,U+2600-26FF,U+FB50-FDFF,U+FE70-FEFF,U+FEFF' \
  --layout-features= --no-hinting --desubroutinize \
  --output-file=wapc/fonts/DejaVuSans-subset.ttf
```

DejaVu Sans is distributed under the Bitstream Vera licence, which allows
redistribution and modification; the full text is in `DejaVuSans-LICENSE.txt` and
travels with the font.
