#!/usr/bin/env bash
set -eu
folder=res/drawable-xxxhdpi
magick "$folder/ic_launcher_background.png" "$folder/ic_launcher_foreground.png" -compose over -composite -gravity center -crop 288x288+0+0 +repage full.png
magick -size 432x432 xc:'#e9dcc4' \( "$folder/ic_launcher_monochrome.png" -channel RGB -fill '#51302a' -colorize 100 +channel \) -compose over -composite -gravity center -crop 288x288+0+0 +repage themed.png
for mode in full themed; do
 for shape in circle round; do
  if [[ $shape == circle ]];then d='circle 143.5,143.5 143.5,0';else d='roundrectangle 0,0,287,287,60,60';fi
  magick "$mode.png" \( -size 288x288 xc:none -fill white -draw "$d" \) -compose CopyOpacity -composite -background '#222426' -alpha remove "$mode-$shape.png"
 done
done
magick montage full-circle.png full-round.png themed-circle.png themed-round.png -tile 2x2 -geometry 288x288+6+6 -background '#222426' preview.png
