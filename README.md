# 프로그래밍입문 강의자료

숙명여자대학교 프로그래밍입문(21102524, Python) 2027년 1학기 강의 슬라이드와 예제 프로그램입니다.

슬라이드는 [Slidev](https://sli.dev)로 만듭니다. 코드가 한 줄씩 실행되는 장면은 손으로 그리지 않고, 예제 프로그램을 실제로 실행해 얻은 데이터로 그립니다. 슬라이드 안의 실행 상자에서는 코드를 고쳐 바로 실행할 수 있습니다 (브라우저 안에서 도는 Python, [Pyodide](https://pyodide.org)).

## 폴더

```
week_01/            주차별 덱. slides.md, examples/ (예제 프로그램), data/ (예제를 실행해 만든 데이터), public/ (그림)
template/           모든 덱이 함께 쓰는 부품과 도구
  components/       코드 상자, 단계별 추적, 순서도 같은 부품
  layouts/          표지, 목차, 간지, 본문, 연습문제 틀
  tools/            데이터 생성, 점검, 내보내기 도구
  catalog/          부품을 하나씩 보여 주는 덱
  sample/           틀과 부품을 시험한 덱
```

## 사용법

Node.js가 필요합니다. 예제에서 데이터를 다시 만들 때는 Python 3도 필요합니다.

```bash
npm ci
npm run dev -- week_01       # 덱을 브라우저로 본다
npm run data -- week_01      # examples/를 실행해 data/를 다시 만든다
npm run check                # 제목, 꼭지, 용어를 점검한다
npm run export -- week_01    # PDF 두 벌을 덱 폴더에 만든다 (배포용, 단계 포함)
npm run build -- week_01     # 정적 사이트를 dist/week_01/에 만든다
```

실행 상자의 중지 버튼과 `input()`은 사이트가 `Cross-Origin-Opener-Policy: same-origin`과 `Cross-Origin-Embedder-Policy: credentialless` 응답 헤더와 함께 제공될 때 동작합니다.

## 라이선스

- 코드: 부품, 도구, 예제 프로그램은 [MIT 라이선스](LICENSE)를 따릅니다.
- 강의 내용: 슬라이드의 글과 그림은 [CC BY-NC-SA 4.0](LICENSE-CC-BY-NC-SA-4.0.txt)을 따릅니다.
- 글꼴: Pretendard와 JetBrains Mono는 SIL Open Font License 1.1을 따릅니다 (`template/styles/fonts/`의 라이선스 파일).
- 숙명여자대학교 교표(`template/assets/smu_logo.*`)는 숙명여자대학교의 자산이며, 위 라이선스가 적용되지 않습니다.
