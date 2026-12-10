# 사역자 청빙·구인 게시판

- 공개 목록: `/jobs/`, 상세: `/jobs/<공고 ID>/`
- 관리자: `/admin/jobs/`. 인증 전에는 공개 데이터만 읽으며, 저장소 전용 GitHub 토큰을 연결한 뒤 변경을 발행한다.
- 원본 출처: `content/job-sources.json`. 현재 협성대 공식 RSS 1곳만 활성화되어 있다. 나머지 출처는 기존 검토·중지 상태를 유지한다.
- 수집 기록: `content/jobs-collected.json`. 관리자 수정은 `content/jobs-overrides.json`에 별도로 보관한다.
- `python3 tools/jobs/collector.py --strict`로 수집하고 `node tools/build-editorial.mjs`로 전체 사이트를 생성한다. 게시판만 다시 생성하려면 `node tools/build-jobs.mjs`를 사용한다.
- GitHub Actions의 **Refresh ministry job board**를 수동 실행하면 수집·검증·발행·Pages 빌드 요청까지 수행한다. 정기 실행은 설정하지 않았다.
- 수집 실패 시 기존 공고와 관리자 수정값을 유지한다. 피드에서 사라졌다는 이유만으로 모집 종료로 바꾸지 않는다. 마감일이 없는 공고는 확인 필요로 표시한다.
- 원문의 짧은 제목·명시된 사실·원문 링크만 색인하며, 지원서나 원문 전체·첨부파일·개인 연락처를 보관하지 않는다. 지원은 원문 모집 기관에서 진행한다.
- 공고 제보는 사용자가 GitHub 작성 화면에서 직접 등록한다. 새 이슈나 메시지를 자동으로 보내지 않는다.
- 콘텐츠 관리자와 청빙 관리자는 최신 커밋의 base tree를 사용하며 강제 덮어쓰기를 하지 않는다. 일반 콘텐츠 발행 때도 게시판 파일과 사이트맵 항목을 보존한다.
- 검증: `node qa/jobs.test.mjs`, `python3 qa/jobs-collector.test.py` 및 기존 사이트 검사.
