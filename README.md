# arch-panel — 건축 과제 패널 자동 생성 스킬

건축 과제 자료(투시도, 도면, 다이어그램 그림)를 한 폴더에 모으면
**1000×2000mm 인쇄용 발표 패널 PDF 한 장**을 만들어 주는 Claude Code 스킬이에요.

- 판형(영역 배치)은 고정이라 언제 뽑아도 같은 모양으로 나와요.
- 자료 파일 이름이 엉망이어도 Claude가 그림을 보고 영역별로 나눠 줘요(원본은 복사만 해요).
- 캡션·짧은 설명 초안을 Claude가 써 주고, 고치고 싶으면 `text.txt`만 고치면 돼요.
- 인쇄용: 재단 여백 3mm, 이미지 원본 화질 유지, 150dpi 미만 그림은 경고해 줘요.

## 설치

Claude Code에서 아래 두 줄을 입력하세요.

```
/plugin marketplace add slkamg0-ai/arch-panel
/plugin install arch-panel@arch-panel
```

그다음 명령창에서 필요한 프로그램을 한 번 설치하세요(Python 3.10 이상 필요).

```
python -m pip install playwright pillow pymupdf
```

PDF 인쇄에는 컴퓨터에 있는 Microsoft Edge나 Chrome을 써요. 둘 다 없으면 이것도 한 번 실행하세요.

```
python -m playwright install chromium
```

## 쓰는 법

Claude에게 이렇게 말하면 돼요.

> 이 폴더로 패널 만들어줘: D:\과제\자료

결과는 `<과제폴더>/output/패널_vN_날짜.pdf`로 저장되고, 다시 뽑을 때마다 번호가 올라가요(덮어쓰지 않아요).

## 과제 폴더 구조

| 폴더 | 영역 |
|---|---|
| 01_title | 메인 투시도 + `info.txt` (제목, 부제, 분반, 교수, 학번, 이름) |
| 02_site | 대지 분석 |
| 03_concept | 컨셉, 리서치 |
| 04_mass | 매스 프로세스, 프로그램 |
| 05_siteplan | 배치도 |
| 06_zoning | 조닝, 기준층 평면 |
| 07_views | 유닛 평면, 투시도, 아이소, 구조 |
| 08_floorplans | 층별 평면 |
| 09_safety | 안전·유니버설 디자인 |
| 10_eco | 친환경·재료 |
| 11_section | 단면도·입면도 |

- 그림은 JPG·PNG만 넣을 수 있어요. PDF·PSD 도면은 PNG로 내보내서 넣어 주세요.
- 빈 폴더의 영역은 빠지고, 옆 영역이 늘어나서 자리를 채워요.
- 각 폴더의 `text.txt`: `파일이름: 캡션` 줄은 캡션, 나머지 줄은 설명글.
- `theme.txt`(선택): `주조색=#7a3b34`, `바탕색=#ece6df`
- 판 크기·영역 비율·재단 여백을 바꾸려면 스킬 폴더의 `layout.json`을 과제 폴더에 복사해서 고치세요.

## 글꼴

제목은 나눔손글씨 붓, 본문은 나눔고딕을 써요. 컴퓨터에 깔려 있으면 그것을, 없으면 인쇄할 때 구글 웹폰트에서 불러와요(인터넷 필요).

## 라이선스

MIT
