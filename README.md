# Zerotyping (MVP)

기존 수학문제가 있는 PDF에서 **문항(현재는 페이지 단위)** 을 추출/선택해 새로운 수학문제 PDF를 만들어주는 웹 앱입니다.

## 기능

- PDF 업로드
- 페이지별 항목 목록(제목/미리보기 텍스트)
- 선택한 페이지로 새 PDF 생성 및 다운로드

## 실행

```bash
python3 -m venv .venv
. .venv/bin/activate
pip install -r backend/requirements.txt
python3 -m uvicorn backend.app.main:app --reload --host 0.0.0.0 --port 8000
```

접속: `http://localhost:8000`

## 주의 (현재 MVP의 한계)

- “한 페이지 안에 여러 문항”을 정확히 자동 분리하려면 OCR/레이아웃 분석이 필요합니다.
- 지금 버전은 **페이지 단위로 분리**하고, 페이지 텍스트에서 `1.` / `1)` 같은 패턴을 찾아 제목만 보강합니다.

## 데이터 저장 위치

- 업로드/생성 파일은 기본적으로 `./.data/` 아래에 저장됩니다.
- 변경하려면 환경변수 `ZEROTYPING_DATA_DIR`를 설정하세요.

