# Perforce CLI Quick Reference for UE5

## 일상 작업

```bash
# 최신 동기화
p4 sync                          # 전체 Sync
p4 sync //nabi/main/...          # 특정 경로만
p4 sync //nabi/main/...@12345    # 특정 Changelist로

# 파일 체크아웃 (수정 시작)
p4 edit Content/Characters/SK_Hero.uasset
p4 edit -c 54321 *.cpp           # 특정 Changelist에 체크아웃

# 새 파일 추가
p4 add Content/NewAsset/T_NewTexture.uasset
p4 add -t binary+wS *.uasset    # 타입 명시

# 파일 삭제
p4 delete Content/Old/OldAsset.uasset

# 변경 되돌리기
p4 revert Content/Characters/SK_Hero.uasset
p4 revert -a                     # Unchanged 파일만 Revert
p4 revert //nabi/main/...        # 전체 Revert

# Submit
p4 submit -d "feat: Add combat system"
p4 submit -c 54321               # 특정 Changelist Submit
```

## Changelist 관리

```bash
# 새 Changelist 생성
p4 change                        # 에디터 열림
p4 change -o | p4 change -i     # 파이프라인용

# Changelist 목록
p4 changes -s pending -u $USER   # 내 Pending CLs
p4 changes -s submitted -m 20    # 최근 20개 Submitted

# 파일을 다른 CL로 이동
p4 reopen -c 54322 Content/Maps/MainLevel.umap

# Default CL → Named CL
p4 reopen -c 54321 //nabi/main/...

# CL 삭제 (빈 CL만)
p4 change -d 54321
```

## Shelve (임시 보관 / 코드 리뷰)

```bash
# Shelve (서버에 임시 저장)
p4 shelve -c 54321

# Shelve 업데이트
p4 shelve -f -c 54321

# Unshelve (다른 사용자가 가져오기)
p4 unshelve -s 54321

# Shelve 삭제
p4 shelve -d -c 54321
```

## 브랜치 / Stream

```bash
# Stream 목록
p4 streams //nabi/...

# Stream 전환
p4 client -s -S //nabi/dev-feature-combat

# Stream 간 머지 (copy up)
p4 merge -S //nabi/main -r       # dev → main

# Stream 간 머지 (copy down)
p4 merge -S //nabi/dev-feature-combat  # main → dev

# 머지 후 Resolve
p4 resolve -am                   # Auto-merge (safe)
p4 resolve -at                   # Accept theirs
p4 resolve -ay                   # Accept yours
```

## 조회 / 상태 확인

```bash
# 열린 파일 목록
p4 opened                        # 내 것만
p4 opened -a                     # 모든 사용자

# 누가 체크아웃 했는지
p4 opened -a Content/Characters/SK_Hero.uasset

# 파일 이력
p4 filelog Content/Characters/SK_Hero.uasset
p4 filelog -m 10 *.cpp           # 최근 10개

# Diff
p4 diff Content/Source/MyFile.cpp
p4 diff2 //nabi/main/...@1000 //nabi/main/...@1100

# 서버 정보
p4 info
p4 client -o                     # 워크스페이스 정보
```

## 관리자 명령

```bash
# Typemap 수정
p4 typemap

# 사용자 관리
p4 users
p4 user -f username

# 서버 상태
p4 monitor show
p4 diskspace

# Lock 강제 해제
p4 unlock -f //nabi/main/Content/Maps/MainLevel.umap

# Obliterate (영구 삭제 — 주의!)
p4 obliterate -y //nabi/main/Content/Temp/...
```

## 유용한 조합

```bash
# 변경된 에셋만 동기화
p4 sync -f Content/...#head

# Submit 전 빌드 확인 워크플로
p4 sync
p4 resolve -am
# → 빌드 확인 →
p4 submit -c <CL>

# 특정 CL의 변경 파일 목록
p4 describe -s 54321

# Depot에서 삭제된 파일 로컬에서도 제거
p4 clean Content/...
```
