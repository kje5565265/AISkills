# /refresh-clangd — clangd compile_commands 재생성

새 코드 / 모듈 / 플러그인 추가로 compile_commands.json 동기화가 필요할 때 호출. 매 빌드마다 돌릴 필요 X.

## 사용법

```
/refresh-clangd
/refresh-clangd engine
/refresh-clangd clear-caches
/refresh-clangd engine clear-caches
```

| 옵션 | 효과 | 비용 |
|---|---|---|
| 인자 없음 | UBT regen + flatten. 프로젝트 측만 동기화 | 1~3분, 프로젝트 변경분만 재인덱싱 |
| `engine` | 위 + 엔진 CDB 재생성. 엔진 측 컴파일 환경도 갱신 | **엔진 8K TU 전체 재인덱싱 트리거 가능 (3~7시간)** |
| `clear-caches` | 양쪽 clangd 캐시 강제 비움 | 전체 재인덱싱 강제 |

기본 (옵션 없음) 으로 충분한 경우 — 새 `.cpp` / `.h` 추가, 일반 코드 수정. `engine` 은 새 모듈 / 플러그인 추가 + 그 모듈의 헤더가 엔진 측 코드에서 참조될 가능성이 있을 때만.

## 실행 절차

1. **인자 파싱** — 사용자 입력에서 `engine`, `clear-caches` 토큰 검사
2. **스크립트 실행** — `PowerShell` 도구로 `Scripts/refresh-clangd-database.ps1` 호출
   - `engine` 있으면 `-RegenerateEngine` 추가
   - `clear-caches` 있으면 `-ClearCaches` 추가
3. **결과 보고** — 출력에서 추출:
   - UBT 결과 (project 엔트리 수)
   - flatten TU 수
   - (engine 옵션 시) generate-engine-cdb 결과
   - 실패 시 stderr / exit code 그대로
4. **후속 안내** — 성공 시:
   ```
   완료. VSCode → Ctrl+Shift+P → 'clangd: Restart language server' 실행하세요.
   ```

## 실패 처리

- UBT 단계 실패 → 즉시 종료, 다음 단계 진행 X
- 후속 단계 실패 → stderr 그대로 보고

## 관련 파일

- `Scripts/refresh-clangd-database.ps1` — 통합 wrapper
- `Scripts/flatten-compile-commands.ps1` — 평탄화 단계
- `Scripts/generate-engine-cdb.ps1` — 엔진 CDB 생성 단계 (engine 옵션 시만)
- `docs/clangd-ue5-vscode-setup.md` — 전체 셋업 가이드 (배경)
