#!/bin/bash
# Пакує весь проєкт (код, рамки, арти, нотатки) у deliver/viyna_bohiv_proekt_backup.zip
cd /home/claude
rm -f /tmp/vb_backup.zip
zip -qr /tmp/vb_backup.zip iriy -x 'iriy/out*' 'iriy/deliver_old/*' 'iriy/deliver/*' 'iriy/__pycache__/*' 'iriy/*/__pycache__/*' 'iriy/art_old/*'
mv /tmp/vb_backup.zip iriy/deliver/viyna_bohiv_proekt_backup.zip
ls -la iriy/deliver/viyna_bohiv_proekt_backup.zip
# легкий архів (код, нотатки, шрифти) — його надсилати користувачу
cd /home/claude && rm -f iriy/deliver/viyna_bohiv_kod_i_notatky.zip && zip -qr iriy/deliver/viyna_bohiv_kod_i_notatky.zip iriy -i 'iriy/*.py' 'iriy/*.md' 'iriy/*.sh' 'iriy/*.csv' 'iriy/frames/*.json' 'iriy/fonts/*'
ls -la iriy/deliver/viyna_bohiv_kod_i_notatky.zip
