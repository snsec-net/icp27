---
theme: default
addons:
  - '@/..'
title: 프로그래밍입문—부품 모음
canvasWidth: 1280
aspectRatio: 16/9
colorSchema: light
fonts:
  sans: Pretendard
  mono: JetBrains Mono
  provider: none
transition: none
sections:
  - 식과 흐름
  - 순서열
  - 참조와 객체
  - 자료형 그림
  - 파일과 도구
  - 실행 상자
layout: cover-page
---

# 주차별 부품 모음

---
layout: divider
---

<div />

---
layout: lecture
section: 1
---

# 식의 계산 순서—함수 호출이 든 식

<EvalSteps name="call_expr" caption="[func() + func() * 2의 계산 순서]" />

---
layout: lecture
section: 1
---

# 식의 계산 순서—단락 평가

<EvalSteps name="short_circuit" />

---
layout: lecture
section: 1
---

# 식의 계산 순서—형변환

<EvalSteps name="convert" show-types />

---
layout: lecture
section: 1
---

# 식의 계산 순서—문자열 연산

<EvalSteps name="str_expr" show-types />

---
layout: lecture
section: 1
---

# if-elif-else 문의 흐름

<FlowTrace name="grade" dense :code-width="452" />

---
layout: lecture
section: 1
---

# for 문의 흐름

<FlowTrace name="loop_sum" />

---
layout: lecture
section: 1
---

# try-except 문의 실행 흐름

<CodeArrows
  name="try_div"
  :arrows="[
    { from: 3, to: 4, label: 'ZeroDivisionError' },
    { from: 2, to: 6, label: 'ValueError' },
    { from: 3, to: 8, label: '오류 없음' },
  ]"
/>

---
layout: lecture
section: 2
---

# 리스트의 인덱싱과 슬라이싱

<SeqView :values="[10, 20, 30, 40, 50, 60, 70, 80]" name="a_list" neg :exprs="['[2]', '[-1]', '[1:5]', '[:3]', '[::3]', '[-3:]', '[::-1]', '[8]']" />

---
layout: lecture
section: 2
---

# 문자열의 인덱싱

<SeqView values="Python" name="word" neg :exprs="['[0]', '[-1]', '[1:4]']" />

---
layout: lecture
section: 2
---

# range()가 만드는 값

<SeqView range="0, 10, 2" />

<SeqView range="5, 0, -1" />

---
layout: lecture
section: 2
---

# 반복 추적 표

<TraceTable name="sum_for" :line="3" :vars="['i', 'total']" caption="[합계가 쌓이는 과정]" />

---
layout: lecture
section: 2
---

# 버블 정렬—비교와 교환

<ArrayTrace name="bubble_sort" list="data" :pointers="['j', 'j+1']" :lines="[5, 6]" pass-var="i" />

---
layout: lecture
section: 2
---

# 버블 정렬—회전별 결과

<ArrayTrace name="bubble_sort" list="data" :pointers="['j', 'j+1']" :lines="[5, 6]" pass-var="i" mode="passes" />

---
layout: lecture
section: 2
---

# 형식 지정과 출력 폭

<FieldCells name="fmt_demo" />

---
layout: lecture
section: 3
---

# 변수와 객체—두 이름이 같은 리스트를 가리킬 때

<RefTrace name="alias_list" />

---
layout: lecture
section: 3
---

# 클래스와 객체—객체가 만들어지는 과정

<RefTrace name="order_class" />

---
layout: lecture
section: 3
---

# 재귀 호출—fib(4)의 호출 과정

<CallTree name="fib" />

---
layout: lecture
section: 3
---

# 클래스 상속—메소드를 찾는 순서

<ClassTree
  :classes="[
    { name: 'Person', attrs: ['name'], methods: ['get_name'] },
    { name: 'Manager', attrs: ['position'], methods: ['info'], parent: 'Person' },
    { name: 'Employee', attrs: ['salary'], methods: ['get_salary'], parent: 'Person' },
  ]"
  :lookup="{ from: 'Manager', name: 'get_name' }"
/>

---
layout: lecture
section: 4
---

# 딕셔너리의 삽입, 수정, 삭제

<DictView
  ask
  name="person"
  :states="[
    [[`'이름'`, `'홍길동'`], [`'나이'`, `26`]],
    [[`'이름'`, `'홍길동'`], [`'나이'`, `26`], [`'몸무게'`, `82`]],
    [[`'이름'`, `'홍길동'`], [`'나이'`, `27`], [`'몸무게'`, `82`]],
    [[`'나이'`, `27`], [`'몸무게'`, `82`]],
  ]"
  :ops="[
    `person = {'이름': '홍길동', '나이': 26}`,
    `person['몸무게'] = 82`,
    `person['나이'] = 27`,
    `del person['이름']`,
  ]"
/>

---
layout: lecture
section: 4
---

# 집합 연산

<VennSets :a="[1, 2, 3, 4, 5, 6]" :b="[4, 5, 6, 7, 8, 9]" :ops="['|', '&', '-', '^']" />

---
layout: lecture
section: 5
---

# 파일 읽기—읽는 위치의 이동

<FileBox name="file_read" newlines />

---
layout: lecture
section: 5
---

# 모듈—여러 파일로 나눈 프로그램

<Files
  step
  :tree="['project/', '  calc.py', '  main.py']"
  :files="[
    { name: 'main.py', code: 'import calc\n\nprint(calc.add(2, 3))\nprint(calc.sub(5, 1))' },
    { name: 'calc.py', code: 'def add(a, b):\n    return a + b\n\ndef sub(a, b):\n    return a - b' },
  ]"
  :links="[
    { from: [0, 1], to: [1, 0], label: 'import' },
    { from: [0, 3], to: [1, 1], label: '호출' },
  ]"
  :output="'5\n4'"
/>

---
layout: lecture
section: 5
---

# 터미널에서 실행하기

<Terminal
  step
  :lines="[
    { cmd: 'python3 --version' },
    { out: 'Python 3.12.9' },
    { cmd: 'python3 hello.py' },
    { out: 'Hello World!' },
  ]"
/>

---
layout: lecture
section: 5
---

# 실행 상자의 구성

<Shot
  src="/demo-shot.png"
  :width="760"
  browser
  url="localhost:3030/16"
  :marks="[
    { x: 44.39, y: 21.53, w: 6.07, h: 5.14, label: '편집—코드 고치기' },
    { x: 50.07, y: 21.53, w: 6.07, h: 5.14, label: '실행—고친 코드 실행' },
    { x: 3.98, y: 63.06, w: 52.66, h: 23.61, label: '출력—실제 실행 결과' },
  ]"
/>

---
layout: lecture
section: 5
---

# HTML 문서에서 태그 찾기

<HtmlTree
  :html="'<ul class=&quot;chart&quot;><li class=&quot;song&quot;><a href=&quot;/song/1&quot;>첫 번째 곡</a><span class=&quot;artist&quot;>가수 A</span></li><li class=&quot;song&quot;><a href=&quot;/song/2&quot;>두 번째 곡</a><span class=&quot;artist&quot;>가수 B</span></li></ul>'"
  :selectors="['li.song', 'li.song a', 'span.artist']"
/>

---
layout: lecture
section: 5
---

# 주차별 강의 계획

<Schedule
  :current="4"
  :weeks="[
    { n: 1, topic: 'Course OT와 개발 환경' },
    { n: 2, topic: '변수와 연산자, 자료형과 입출력' },
    { n: 3, topic: '조건문' },
    { n: 4, topic: '반복문' },
    { n: 5, topic: '함수' },
    { n: 6, topic: '리스트' },
    { n: 7, topic: '여러 가지 자료형' },
    { n: 8, topic: '중간고사', note: '시험' },
    { n: 9, topic: '모듈과 활용' },
    { n: 10, topic: '예외 처리와 파일 입출력' },
    { n: 11, topic: '클래스' },
    { n: 12, topic: '클래스 (계속)' },
    { n: 13, topic: '라이브러리 활용' },
    { n: 14, topic: '알고리즘' },
    { n: 15, topic: '기말고사', note: '시험' },
  ]"
/>

---
layout: lecture
section: 5
---

# 처리 과정 그림

<Pipeline
  step
  :stages="[
    { label: '소스코드', body: 'print(1 + 2)', kind: 'code', sub: 'add.py' },
    { label: 'Python 인터프리터', body: '한 줄씩 읽어 실행' },
    { label: '실행 결과', body: '3', kind: 'out' },
  ]"
  :links="['읽기', '출력']"
  caption="[Python 프로그램이 실행되는 과정]"
/>

---
layout: lecture
section: 6
---

# 파일—읽기

<RunCode name="read_file" spaces="all" dense />

<div class="run-side">

- `scores.txt` 탭—프로그램이 읽는 파일
- 파일 내용을 고친 뒤 실행하면 고친 내용으로 계산
- 실행은 늘 `read_file.py`로 시작

</div>

---
layout: lecture
section: 6
---

# 파일—쓰기

- `gugu.txt` 탭—프로그램이 새로 만든 파일

<RunCode name="write_file" side out-spaces />

---
layout: lecture
section: 6
---

# 파일—덧붙이기

<RunCode name="append_log" dense />

<div class="run-side">

- `log.txt`는 실행 전 두 줄
- 덧붙인 줄을 바탕색으로 표시
- 다시 실행해도 세 줄

</div>

---
layout: lecture
section: 6
---

# 모듈—main.py와 calc.py

<RunCode name="calc_main" />

<div class="run-side">

- 탭마다 파일 하나
- 편집은 보고 있는 탭에 적용
- `calc.py`를 고치고 실행하면 고친 함수로 계산

</div>

---
layout: lecture
section: 6
---

# 난수와 시각—시드 고정

<RunCode name="dice" fixed />

<div class="run-side">

- `fixed`—기본 출력과 같은 시드로 실행
- 몇 번 실행해도 같은 결과

</div>

---
layout: lecture
section: 6
---

# 난수와 시각—고정하지 않은 실행

<RunCode name="dice" />

<div class="run-side">

- 기본 출력은 시드 7로 만든 결과
- 실행할 때마다 다른 결과

</div>

---
layout: lecture
section: 6
---

# 난수와 시각—현재 시각

<RunCode name="now_clock" fixed />

<div class="run-side">

- 현재 시각을 2027-03-08 10:00:00으로 고정
- `time.sleep(1)`만큼 시계가 1초 진행

</div>

---
layout: lecture
section: 6
---

# 긴 출력—실행 상자

<RunCode name="long_out" side />

---
layout: lecture
section: 6
---

# 긴 출력—출력 상자

<div class="col-l">

- 40줄 가운데 앞 3줄과 끝 2줄 표시

</div>

<div class="col-r">
<OutputBox :text="Array.from({ length: 40 }, (_, i) => `${i + 1}번째 줄`).join('\n')" :elide="[3, 2]" spaces />
</div>

---
layout: lecture
section: 6
---

# 긴 출력—입력별 실행

<Runs name="gugudan" :elide="[3, 2]" />

---
layout: lecture
section: 6
---

# 긴 출력—단계별 추적

<TraceViewer name="gugudan" :elide="[2, 2]" />

---
layout: lecture
section: 6
---

# 녹화한 출력—네트워크 요청

<RunCode name="fetch_pages" dense />

<div class="run-side">

- 페이지 안에서 실행할 수 없는 프로그램
- 빌드 때 실행한 출력을 녹화한 속도로 재생

</div>

---
layout: lecture
section: 6
---

# 녹화한 출력—그림 파일

<RunCode name="plot_scores" side out-tab="scores.png" />

---
layout: lecture
section: 6
---

# 단계별 추적—실행할 줄 지목 후 결과 공개

<TraceViewer name="loop_sum" :ask="[1, 2, 3, 6]" />

---
layout: lecture
section: 6
---

# 단계별 추적—변수 칸 없이

<TraceViewer name="quote" no-vars ask out-spaces />

<div v-click class="run-side">

- `no-vars`—변수를 배우기 전의 예제
- 오른쪽 칸에는 추적이 끝난 뒤 정리 글

</div>
