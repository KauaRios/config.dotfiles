#!/usr/bin/env bash
# Configura automaticamente o monitor do notebook (eDP*) à esquerda
# e o monitor externo (HDMI*) à direita em 1920x1080 @ 144 Hz (quando disponível).
# Se existir um layout salvo pelo arandr em ~/.screenlayout/monitores.sh, ele tem prioridade.
set -euo pipefail

if [[ -f $HOME/.screenlayout/monitores.sh ]]; then
    exec bash "$HOME/.screenlayout/monitores.sh"
fi

command -v xrandr >/dev/null 2>&1 || exit 0

query=$(xrandr --query)

edp=$(printf '%s\n' "$query" | awk '$2 == "connected" && $1 ~ /^eDP/ { print $1; exit }')
hdmi=$(printf '%s\n' "$query" | awk '$2 == "connected" && $1 ~ /^HDMI/ { print $1; exit }')

rate_for() {
    local output=$1
    printf '%s\n' "$query" | awk -v out="$output" '
        $1 == out && $2 == "connected" { in_out = 1; next }
        in_out && /^[^ ]/ { in_out = 0 }
        in_out && $1 == "1920x1080" {
            for (i = 2; i <= NF; i++) {
                r = $i
                gsub(/[*+]/, "", r)
                if (r + 0 >= 140 && r + 0 <= 145) {
                    print r
                    exit
                }
            }
        }
    '
}

if [[ -n $edp && -n $hdmi ]]; then
    edp_rate=$(rate_for "$edp")
    hdmi_rate=$(rate_for "$hdmi")

    edp_args=(--output "$edp" --mode 1920x1080 --pos 0x0 --rotate normal)
    [[ -n $edp_rate ]] && edp_args+=(--rate "$edp_rate")

    hdmi_args=(--output "$hdmi" --primary --mode 1920x1080 --right-of "$edp" --rotate normal)
    [[ -n $hdmi_rate ]] && hdmi_args+=(--rate "$hdmi_rate")

    xrandr "${edp_args[@]}" "${hdmi_args[@]}"
elif [[ -n $edp ]]; then
    edp_rate=$(rate_for "$edp")
    if [[ -n $edp_rate ]]; then
        xrandr --output "$edp" --primary --mode 1920x1080 --rate "$edp_rate" --pos 0x0
    else
        xrandr --output "$edp" --primary --auto
    fi
elif [[ -n $hdmi ]]; then
    hdmi_rate=$(rate_for "$hdmi")
    if [[ -n $hdmi_rate ]]; then
        xrandr --output "$hdmi" --primary --mode 1920x1080 --rate "$hdmi_rate" --pos 0x0
    else
        xrandr --output "$hdmi" --primary --auto
    fi
fi
