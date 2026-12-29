#!/usr/bin/env bash
set -euo pipefail

if ! command -v kpackagetool6 >/dev/null 2>&1; then
    echo "Error: kpackagetool6 not found" >&2
    exit 1
fi
if ! command -v flock >/dev/null 2>&1; then
    echo "Error: flock not found" >&2
    exit 1
fi

SCRIPT_PATH="$(readlink -f -- "${BASH_SOURCE[0]}")"
DIR="$(CDPATH= cd -- "$(dirname -- "$SCRIPT_PATH")" && pwd)"
ID="m3expressivetasks"
data_home="${XDG_DATA_HOME:-$HOME/.local/share}"
# An XDG data home must be absolute; Qt ignores relative entries.
[[ "$data_home" = /* ]] || data_home="$HOME/.local/share"
package_root="$data_home/plasma/plasmoids"
installed="$package_root/$ID"

mkdir -p -- "$package_root"
# Serialize invocations of this installer; never use --show, which may find a system package.
exec 9>>"$data_home/plasma/.$ID-install.lock"
flock -x 9
package_tool=(kpackagetool6 --type Plasma/Applet --packageroot "$package_root")

if [[ ! -e "$installed" && ! -L "$installed" ]]; then
    "${package_tool[@]}" --install "$DIR"
    exit 0
fi
if [[ ! -d "$installed" || -L "$installed" ]]; then
    echo "Refusing to upgrade non-directory or symbolic link: $installed" >&2
    exit 1
fi

# KPackage upgrades uninstall the previous package before installing the replacement.
# Keep a private backup outside the plasmoid discovery directory until success.
backup="$(mktemp -d -- "$data_home/plasma/.$ID-backup.XXXXXX")"
if ! cp -a -- "$installed" "$backup/$ID"; then
    echo "Could not back up $installed; upgrade cancelled. Backup: $backup" >&2
    exit 1
fi

if "${package_tool[@]}" --upgrade "$DIR"; then
    rm -rf -- "$backup"
else
    status=$?
    # Never overwrite anything appearing at the destination (including a partial install).
    if [[ ! -e "$installed" && ! -L "$installed" ]] &&
       mv -nT -- "$backup/$ID" "$installed" && [[ ! -e "$backup/$ID" ]]; then
        rmdir -- "$backup"
        echo "Upgrade failed; previous local package restored." >&2
    else
        echo "Upgrade failed; previous local package preserved in $backup/$ID" >&2
    fi
    exit "$status"
fi
