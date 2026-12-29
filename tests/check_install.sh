#!/usr/bin/env bash
set -euo pipefail
repo="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
tmp=$(mktemp -d)
trap 'rm -rf -- "$tmp"' EXIT
export HOME="$tmp/home"
export XDG_DATA_HOME="$tmp/data dir"
export GLOBAL="$tmp/global"
export CALLS="$tmp/calls"
export PATH="$tmp/bin:$PATH"
mkdir -p "$HOME" "$tmp/bin" "$GLOBAL"
printf global > "$GLOBAL/payload"
cat > "$tmp/bin/kpackagetool6" <<'MOCK'
#!/usr/bin/env bash
set -euo pipefail
root=''; action=''
while (($#)); do
  case $1 in
    --type) shift ;;
    --packageroot) root=$2; shift ;;
    --show) echo show >> "$CALLS"; exit 0 ;;
    --install|--upgrade) action=$1; shift ;;
    *) exit 99;;
  esac
  shift
done
[[ $root == "$XDG_DATA_HOME/plasma/plasmoids" ]]
# A second independently opened file description must not acquire the lock.
if flock -n "$(dirname "$root")/.m3expressivetasks-install.lock" true; then
    echo "Installer did not acquire the per-applet lock" >&2
    exit 98
fi
target="$root/m3expressivetasks"
printf '%s\n' "$action" >> "$CALLS"
case $action in
   --install) [[ ! -e "$target" ]]; mkdir -p "$target"; echo installed > "$target/payload" ;;
   --upgrade)
      [[ -d "$target" ]]; rm -rf -- "$target"
      case "$MODE" in
        fail) exit 37 ;;
        conflict) mkdir -p "$target"; echo other > "$target/payload"; exit 38 ;;
        ok) mkdir -p "$target"; echo upgraded > "$target/payload" ;;
      esac ;;
   *) exit 99;;
esac
MOCK
chmod +x "$tmp/bin/kpackagetool6"
ROOT="$XDG_DATA_HOME/plasma/plasmoids"
TARGET="$ROOT/m3expressivetasks"
export MODE=ok
bash "$repo/install.sh"
[[ $(cat "$CALLS") == --install ]]
[[ $(cat "$GLOBAL/payload") == global && $(cat "$TARGET/payload") == installed ]]
export MODE=fail
rc=0; bash "$repo/install.sh" || rc=$?
[[ $rc == 37 && $(cat "$TARGET/payload") == installed ]]
[[ $(find "$XDG_DATA_HOME/plasma" -maxdepth 1 -name '.m3expressivetasks-backup.*' -print | wc -l) == 0 ]]
export MODE=ok
bash "$repo/install.sh"
[[ $(cat "$TARGET/payload") == upgraded ]]
[[ $(find "$XDG_DATA_HOME/plasma" -maxdepth 1 -name '.m3expressivetasks-backup.*' -print | wc -l) == 0 ]]
export MODE=conflict
rc=0; bash "$repo/install.sh" || rc=$?
[[ $rc == 38 && $(cat "$TARGET/payload") == other ]]
backups=("$XDG_DATA_HOME/plasma"/.m3expressivetasks-backup.*/m3expressivetasks/payload)
[[ ${#backups[@]} == 1 && $(cat "${backups[0]}") == upgraded ]]
[[ $(cat "$GLOBAL/payload") == global ]]
# A user-local symlink must not cause the installer to modify a system package.
rm -rf -- "$TARGET"
ln -s -- "$GLOBAL" "$TARGET"
count=$(wc -l < "$CALLS")
rc=0; bash "$repo/install.sh" || rc=$?
[[ $rc == 1 && -L "$TARGET" && $(wc -l < "$CALLS") == "$count" ]]
[[ $(cat "$GLOBAL/payload") == global ]]
echo 'installer: all checks passed'
