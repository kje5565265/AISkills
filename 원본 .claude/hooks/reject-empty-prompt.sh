#!/usr/bin/env bash
set -euo pipefail

# Claude Code UserPromptSubmit hook.
# 목적: remote-control에서 스크린샷만 첨부하고 텍스트가 비어 있는 입력에 더미 문맥을 추가한다.
# 이유: Claude Code 2.1.x에서 텍스트 없는 이미지 단독 턴이 세션 JSONL에 빈 text block을 만들면
#       이후 API Error 400(messages: text content blocks must be non-empty)로 세션이 깨질 수 있다.

payload="$(cat)"
log_dir="${CLAUDE_PROJECT_DIR:-$(pwd)}/.claude/logs"
mkdir -p "$log_dir" 2>/dev/null || true
printf '%s\n' "$payload" >> "$log_dir/user-prompt-submit-last.json" 2>/dev/null || true

CLAUDE_HOOK_PAYLOAD="$payload" python3 - <<'PY'
import json
import os
import sys

raw = os.environ.get("CLAUDE_HOOK_PAYLOAD", "")
try:
	data = json.loads(raw) if raw.strip() else {}
except Exception:
	# Hook 입력 형식이 예상과 다르면 차단하지 않는다.
	sys.exit(0)

texts = []
image_like = False

def walk(value):
	global image_like
	if isinstance(value, dict):
		# Claude hook 버전에 따라 prompt, message, transcript, content 등으로 들어올 수 있어
		# 모든 dict/list를 재귀 탐색한다.
		type_value = str(value.get("type", "")).lower()
		if type_value in {"image", "image_url", "input_image", "screenshot"}:
			image_like = True
		for key, child in value.items():
			key_lower = str(key).lower()
			if key_lower in {"text", "prompt", "message", "userprompt", "user_prompt"} and isinstance(child, str):
				texts.append(child)
			# 이미지 첨부를 암시하는 흔한 키도 감지한다.
			if key_lower in {"image", "images", "imageurl", "image_url", "screenshot", "screenshots", "attachments", "files"}:
				if child not in (None, "", [], {}):
					image_like = True
			walk(child)
	elif isinstance(value, list):
		for child in value:
			walk(child)
	elif isinstance(value, str):
		# data URL 또는 이미지 파일 경로가 hook payload 안에 직접 들어오는 경우 방어.
		lower = value.lower()
		if lower.startswith("data:image/") or lower.endswith((".png", ".jpg", ".jpeg", ".webp", ".gif")):
			image_like = True

walk(data)

has_text = any(t.strip() for t in texts)

if image_like and not has_text:
	# UserPromptSubmit hook은 원본 prompt 자체를 수정하지는 못하지만,
	# exit 0 + additionalContext로 Claude 입력 문맥에 더미 텍스트를 추가할 수 있다.
	# 이 방식은 사용자가 이미지 단독 전송을 반복해도 세션 흐름을 끊지 않기 위한 완화책이다.
	print(json.dumps({
		"hookSpecificOutput": {
			"hookEventName": "UserPromptSubmit",
			"additionalContext": "첨부 이미지",
		}
	}, ensure_ascii=False))
	sys.exit(0)

# 이미지 감지가 안 되더라도 완전 빈 텍스트 prompt는 위험하므로 차단한다.
# 단, hook payload 형식을 모르겠는 경우(text 필드 자체가 없는 경우)는 오탐 방지를 위해 통과.
if texts and not has_text:
	print(
		"빈 텍스트 Claude Code 입력을 차단했습니다.\n"
		"이미지 첨부 없이 텍스트만 완전히 비어 있는 입력은 처리하지 않습니다.",
		file=sys.stderr,
	)
	sys.exit(2)

sys.exit(0)
PY
