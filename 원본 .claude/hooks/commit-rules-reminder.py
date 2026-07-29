# 커밋/푸시 신호 감지 시 commit-message-rules 로드 + 컬럼 실측 리마인더 주입.
# UserPromptSubmit 훅 — stdin 의 프롬프트에 트리거 키워드가 있으면
# additionalContext 를 출력해 모델 컨텍스트에 주입한다. 키워드가 없으면 무출력.
# Windows python 의 stdin 기본 인코딩이 UTF-8 이 아니라 buffer 레벨로 명시 디코딩한다.
import sys
import json

raw = sys.stdin.buffer.read().decode("utf-8", "replace")
try:
	data = json.loads(raw)
	prompt = data.get("prompt") or data.get("user_prompt") or data.get("userPrompt") or ""
except Exception:
	# JSON 파싱 실패 시 원문 전체를 대상으로 폴백
	prompt = raw

keywords = ["커밋", "푸시", "올려줘", "깃에 올리", "commit", "push"]
if any(k in prompt for k in keywords):
	reminder = "커밋/푸시 신호가 감지되었습니다. git commit 전에 commit-message-rules 스킬을 로드한다."
	out = {
		"hookSpecificOutput": {
			"hookEventName": "UserPromptSubmit",
			"additionalContext": reminder,
		}
	}
	sys.stdout.buffer.write(json.dumps(out, ensure_ascii=False).encode("utf-8"))
