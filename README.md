# ☃ ASCII Snow Globe

글자로만 그린 스노우볼 애니메이션. 재미로 만든 크리스마스 장난감입니다.

**▶ 웹에서 바로 보기: https://songseunghyeon01.github.io/ascii-snow-globe/**

눈이 내려 바닥에 쌓이고, 흔들면 다시 휘날립니다.

## 터미널 버전 (Python)

```bash
python snow_globe.py
```

- 스페이스 / 엔터: 흔들기 (16초마다 저절로도 흔들려요)
- `q` / `Ctrl+C`: 종료
- 외부 라이브러리 없음. ANSI 색상을 지원하는 터미널(Windows Terminal, macOS/Linux 터미널)에서 실행하세요.

## 웹 버전 (HTML)

`index.html`을 브라우저로 열면 됩니다.

- 스노우볼 클릭 / 스페이스바: 흔들기
- 받침대 문구: "퇴근 축하해"
- ♪ 음악: 들어오면 자동 재생(브라우저가 막으면 첫 터치 때 시작).
- ♪ 음악 켜기: 오르골 소리로 *We Wish You a Merry Christmas* (퍼블릭 도메인 캐럴)를 Web Audio로 직접 합성해 재생
- 내 음악 파일: 가지고 있는 음악 파일을 골라 반복 재생 (브라우저 안에서만 재생되고 업로드되지 않음)
- 반짝이는 별과 별똥별 배경
