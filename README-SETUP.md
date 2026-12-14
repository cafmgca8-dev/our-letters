# 우리들의 편지 — Vercel 배포용

app.py와 requirements.txt를 저장소 최상위에 업로드합니다. Flask 프리셋, Root Directory ./로 배포하면 데이터베이스 연결 전에는 준비 화면만 표시됩니다.

운영은 학교 승인 후 전용 PostgreSQL 데이터베이스를 별도로 연결해야 합니다. Vercel 환경 변수에 DATABASE_URL (SSL 지원 연결 URI), LETTER_INITIAL_ADMIN, LETTER_INITIAL_WRITER1~5 (각각 서로 다른 20~100자 무작위 비밀번호)를 비밀 값으로 설정하고 재배포합니다. 비밀번호나 연결 URI를 GitHub 또는 채팅에 올리지 마세요. 최초 요청에서 별도 스키마와 계정이 생성됩니다. 실제 개인정보를 입력하기 전에 권한·접근·삭제·백업·로그인 제한·보관 정책을 점검해야 합니다. 서버/DB 관리자는 편지 평문에 접근할 수 있습니다. 학생별 열람 코드가 필요합니다. 실제 PostgreSQL/Vercel 연동은 아직 테스트되지 않았습니다.
