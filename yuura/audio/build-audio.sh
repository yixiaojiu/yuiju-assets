#!/bin/sh
# 把下载的 CC0 原始素材裁切、淡入淡出、统一响度后输出到 OUT（sfx 为 wav，music 为 mp3）。
set -e
SRC="$1"; LOFI="$2"; OUT="$3"
mkdir -p "$OUT/sfx" "$OUT/music"
calc() { awk "BEGIN{printf \"%.4f\", $1}"; }

# 单次音效：起点 时长 淡入 淡出 → 22.05kHz 单声道 wav，峰值归一到 -3 dBFS
cut() { # name src start dur fadein fadeout
  tmp="$OUT/sfx/.$1.wav"
  ffmpeg -v error -y -ss "$3" -t "$4" -i "$2" -ac 1 -ar 32000 \
    -af "afade=t=in:d=$5,afade=t=out:st=$(calc "$4 - $6"):d=$6" "$tmp"
  peak=$(ffmpeg -nostats -i "$tmp" -af volumedetect -f null - 2>&1 | sed -n 's/.*max_volume: \(-\{0,1\}[0-9.]*\) dB/\1/p')
  ffmpeg -v error -y -i "$tmp" -af "volume=$(calc "-3 - ($peak)")dB" -c:a pcm_s16le "$OUT/sfx/$1.wav"
  rm "$tmp"
}

# 无缝循环：取 [a, b]，把 a 之前 x 秒的素材淡入叠到结尾 x 秒上，循环接回 a 时没有断口
loop() { # name src a b x channels rate
  ffmpeg -v error -y -i "$2" -filter_complex "\
    [0:a]atrim=$3:$(calc "$4 - $5"),asetpts=N/SR/TB[body];\
    [0:a]atrim=$(calc "$4 - $5"):$4,asetpts=N/SR/TB,afade=t=out:d=$5[tailout];\
    [0:a]atrim=$(calc "$3 - $5"):$3,asetpts=N/SR/TB,afade=t=in:d=$5[tailin];\
    [tailout][tailin]amix=inputs=2:normalize=0[tail];\
    [body][tail]concat=n=2:v=0:a=1" -ac "$6" -ar "$7" -c:a pcm_s16le "$OUT/sfx/$1.wav"
}

cut clock-tick      "$SRC/bsb-1567.ogg" 0.17 0.55 0.005 0.25
cut clock-tock      "$SRC/bsb-1567.ogg" 0.97 0.55 0.005 0.25
cut step-1          "$SRC/bsb-0373.ogg" 0.07 0.40 0.005 0.15
cut step-2          "$SRC/bsb-0373.ogg" 1.52 0.40 0.005 0.15
cut step-3          "$SRC/bsb-0373.ogg" 3.67 0.40 0.005 0.15
cut step-4          "$SRC/bsb-0373.ogg" 5.83 0.40 0.005 0.15
cut espresso        "$SRC/fs-475084_288104.ogg" 36.8 5.0 0.15 1.2
cut cash-register   "$SRC/fs-475915_1693743.ogg" 10.6 2.2 0.01 0.6
cut door-open       "$SRC/bsb-0336.ogg" 0.10 2.35 0.02 0.3
cut door-close      "$SRC/bsb-0336.ogg" 2.45 2.50 0.02 0.3
cut wind-chime      "$SRC/fs-501168_4648939.ogg" 0.30 3.90 0.01 0.8
cut chair-creak     "$SRC/fs-590171_8198141.ogg" 0.0 2.0 0.01 0.4
cut needle-drop     "$SRC/bsb-0587.ogg" 0.30 2.9 0.005 0.8
cut needle-lift     "$SRC/bsb-0588.ogg" 5.30 1.7 0.01 0.6
loop vinyl-crackle  "$SRC/bsb-2547.ogg" 1.5 7.0 0.5 1 32000
loop room-tone      "$SRC/bsb-2458.ogg" 6.0 46.0 2.0 1 22050

# lofi：整体增益调到 -18 LUFS（只降不升，不做动态压缩），160k mp3
n=1
for t in "16 HoliznaCC0 - Letting Go Of The Past" "06 HoliznaCC0 - Old Age" "03 HoliznaCC0 - Blue Skies.mp3" "21 HoliznaCC0 - Clouds" "05 HoliznaCC0 - Opinions"; do
  f=$(ls "$LOFI"/*/"$t.ogg")
  lufs=$(ffmpeg -nostats -i "$f" -af ebur128 -f null - 2>&1 | grep -A1 "Integrated loudness" | sed -n 's/.*I: *\(-[0-9.]*\) LUFS/\1/p' | tail -1)
  name=$(echo "$t" | sed 's/^[0-9]* HoliznaCC0 - //; s/\.mp3$//' | tr 'A-Z' 'a-z' | sed 's/[^a-z0-9]\{1,\}/-/g; s/-$//')
  ffmpeg -v error -y -i "$f" -af "volume=$(calc "-18 - ($lufs)")dB" -c:a libmp3lame -b:a 160k "$OUT/music/0$n-$name.mp3"
  n=$((n + 1))
done
