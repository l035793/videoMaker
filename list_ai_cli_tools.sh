#!/usr/bin/env bash
set -euo pipefail

PATTERN='copilot|codeium|tabnine|cursor|aider|cline|codex|openai|anthropic|claude|gemini|gpt|aichat|llm|sgpt|qwen|tongyi|dashscope|bailian|wenxin|ernie|baidu|spark|xinghuo|iflytek|zhipu|glm|chatglm|bigmodel|kimi|moonshot|hunyuan|tencent|pangu|huawei|minimax|abab|tiangong|kunlun|pixiu|moss|yuanshen|sensechat|sensetime|internlm|shusheng|baichuan|xingchen|xunfei|aliyun|alibaba|doubao|byte|bytedance|volcengine|hunyuan|qianfan'
STRICT="${STRICT:-1}"
# Known false positives / non-dev tools
EXCLUDE='^(bytedance-(feishu|lark).*)$|^(spark-.*)$|^xcursorgen$'
# Known CLI names for AI/dev assistants (strict allowlist)
ALLOW='^(aider|cline|codex|codex-linux-sandbox|cursor|cursor-agent|gemini|gemini-cli|gpt|llm|sgpt|aichat|openai|anthropic|claude|qwen|qwen-code|copilot|codeium|tabnine|chatgpt|chatglm|glm|kimi|moonshot|minimax|moss|internlm|baichuan|zhipu|bigmodel|hunyuan|qianfan|wenxin|ernie|dashscope|tongyi)$'
MODE="${1:-fast}"

section() {
  printf '\n== %s ==\n' "$1"
}

run() {
  # Show command then run it; don't fail the whole script on non-zero
  printf '\n$ %s\n' "$*"
  "$@" || true
}

BIN_DIRS=(/usr/bin /usr/local/bin ~/.local/bin ~/.cargo/bin ~/.npm/bin ~/.nvm/versions/node/*/bin)

has_cmd() {
  command -v "$1" >/dev/null 2>&1
}

run_if_exists() {
  if has_cmd "$1"; then
    run "$@"
  else
    printf '\n$ %s\n' "$*"
    printf '(%s not installed)\n' "$1"
  fi
}

list_bin_matches() {
  for d in "${BIN_DIRS[@]}"; do
    [ -d "$d" ] && ls -1 "$d" 2>/dev/null || true
  done | rg -i "${PATTERN}" | sort -u | filter_strict
}

filter_strict() {
  if [ "${STRICT}" = "1" ]; then
    rg -v -i "${EXCLUDE}" | rg -i "${ALLOW}"
  else
    rg -v -i "${EXCLUDE}"
  fi
}

path_matches() {
  compgen -c | rg -i "${PATTERN}" | sort -u | filter_strict
}

get_version() {
  local cmd="$1"
  local out=""
  if command -v "$cmd" >/dev/null 2>&1; then
    out="$(timeout 2s "$cmd" --version 2>/dev/null | head -n 1 | tr -d '\r' || true)"
    if [ -z "$out" ]; then
      out="$(timeout 2s "$cmd" -v 2>/dev/null | head -n 1 | tr -d '\r' || true)"
    fi
  fi
  printf '%s' "$out"
}

section "1) Discover candidate CLI names from PATH and common bins"
run path_matches
run list_bin_matches

if [ "${MODE}" = "fast" ]; then
  section "Summary (fast mode)"
  {
    path_matches || true
    list_bin_matches || true
  } | sort -u | awk '{printf "%-28s %s\n", $1, "path"}'
  exit 0
fi

section "2) Installed package sources (may include non-CLI matches)"
run bash -lc "apt list --installed 2>/dev/null | rg -i '${PATTERN}'"
if has_cmd snap; then run bash -lc "snap list | rg -i '${PATTERN}'"; else printf '\n$ snap list | rg -i %s\n(snap not installed)\n' "${PATTERN}"; fi
if has_cmd pipx; then run bash -lc "pipx list | rg -i '${PATTERN}'"; else printf '\n$ pipx list | rg -i %s\n(pipx not installed)\n' "${PATTERN}"; fi
if has_cmd python3; then run bash -lc "python3 -m pip list --user | rg -i '${PATTERN}'"; else printf '\n$ python3 -m pip list --user | rg -i %s\n(python3 not installed)\n' "${PATTERN}"; fi
if has_cmd npm; then run bash -lc "npm ls -g --depth=0 2>/dev/null | rg -i '${PATTERN}'"; else printf '\n$ npm ls -g --depth=0 | rg -i %s\n(npm not installed)\n' "${PATTERN}"; fi
if has_cmd cargo; then run bash -lc "cargo install --list 2>/dev/null | rg -i '${PATTERN}'"; else printf '\n$ cargo install --list | rg -i %s\n(cargo not installed)\n' "${PATTERN}"; fi
run bash -lc "ls -1 ~/go/bin 2>/dev/null | rg -i '${PATTERN}'"
if has_cmd gem; then run bash -lc "gem list | rg -i '${PATTERN}'"; else printf '\n$ gem list | rg -i %s\n(gem not installed)\n' "${PATTERN}"; fi

section "3) Detailed report (CLI name + version + source)"
TMP_DIR="$(mktemp -d)"
PATH_MATCHES="${TMP_DIR}/path_matches.txt"
SOURCES="${TMP_DIR}/sources.txt"

compgen -c | rg -i "${PATTERN}" | sort -u > "${PATH_MATCHES}" || true
list_bin_matches >> "${PATH_MATCHES}" || true
sort -u "${PATH_MATCHES}" -o "${PATH_MATCHES}" || true

> "${SOURCES}"
apt list --installed 2>/dev/null | rg -i "${PATTERN}" | sed -E 's#/.*##' | awk '{print $1 "\tapt"}' >> "${SOURCES}" || true
if has_cmd snap; then snap list 2>/dev/null | rg -i "${PATTERN}" | awk '{print $1 "\tsnap"}' >> "${SOURCES}" || true; fi
if has_cmd pipx; then pipx list | rg -i "${PATTERN}" | awk '{print $1 "\tpipx"}' >> "${SOURCES}" || true; fi
if has_cmd python3; then python3 -m pip list --user | rg -i "${PATTERN}" | awk '{print $1 "\tpip"}' >> "${SOURCES}" || true; fi
if has_cmd npm; then npm ls -g --depth=0 2>/dev/null | rg -i "${PATTERN}" | sed -E 's/^[├└]── //; s/@.*$//' | awk '{print $1 "\tnpm"}' >> "${SOURCES}" || true; fi
if has_cmd cargo; then cargo install --list 2>/dev/null | rg -i "${PATTERN}" | awk '{print $1 "\tcargo"}' >> "${SOURCES}" || true; fi
ls -1 ~/go/bin 2>/dev/null | rg -i "${PATTERN}" | awk '{print $1 "\tgo"}' >> "${SOURCES}" || true
if has_cmd gem; then gem list | rg -i "${PATTERN}" | awk '{print $1 "\tgem"}' >> "${SOURCES}" || true; fi
sort -u "${SOURCES}" -o "${SOURCES}" || true

printf '%-28s %-18s %s\\n' "CLI" "Version" "Sources"
printf '%-28s %-18s %s\\n' "----------------------------" "------------------" "-------"

while IFS= read -r cmd; do
  version="$(get_version "$cmd")"
  sources="$(rg -i "^${cmd}\t" "${SOURCES}" 2>/dev/null | awk '{print $2}' | paste -sd ',' -)"
  if [ -z "$sources" ]; then
    sources="path"
  fi
  if [ -z "$version" ]; then
    version="-"
  fi
  printf '%-28s %-18s %s\\n' "$cmd" "$version" "$sources"
done < "${PATH_MATCHES}"

rm -rf "${TMP_DIR}"
section "Done"
