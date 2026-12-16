---
theme: default
addons:
  - '@/..'
title: Week 04—반복문과 함수
canvasWidth: 1280
aspectRatio: 16/9
colorSchema: light
fonts:
  sans: Pretendard
  mono: JetBrains Mono
  provider: none
transition: none
sections:
  - title: 식의 계산
    items: [연산 순서]
  - title: 반복문
    items:
      - for 문의 구조
      - range()가 만드는 값
      - for 문의 실행 과정
      - "[실습] 짝수의 합 고쳐 보기"
      - "[실습] 입력받은 수까지의 합"
  - title: 함수
    items: [함수 호출과 변수 범위]
layout: cover-page
---

# Week 04—반복문과 함수

---
layout: goals
---

# 학습 목표

- 연산자 우선순위에 따른 식의 계산 순서를 이해한다.
- for 문의 구조와 range() 함수를 익힌다.
- for 문의 실행 과정을 한 줄씩 따라가 본다.
- 함수 호출 과정과 변수의 범위를 이해한다.

---
layout: contents
---

---
layout: divider
section: 1
---

---
layout: lecture
section: 1
handout: last
---

# 연산 순서—계산 과정

- 우선순위에 따라 묶은 뒤 왼쪽부터 하나씩 계산

<ExprLadder name="expr_precedence" caption="[2 + 3 * 4 ** 2 // 5 - (1 + 2)의 계산 순서]" />

---
layout: lecture
section: 1
handout: last
---

# 연산 순서—연산자 우선순위

<HlGroup class="prec">
<div class="prec-expr"><span>2 </span><Hl at="4">+</Hl><span> 3 </span><Hl at="3">*</Hl><span> 4 </span><Hl at="2">**</Hl><span> 2 </span><Hl at="3">//</Hl><span> 5 </span><Hl at="4">-</Hl><span>{{ ' ' }}</span><Hl at="1">(1 + 2)</Hl></div>
<div class="prec-table">
<div class="prec-head"><span>연산자</span><span>연산</span></div>
<Hl at="1" block class="prec-row"><code>( )</code><span>괄호</span></Hl>
<Hl at="2" block class="prec-row"><code>**</code><span>거듭제곱</span></Hl>
<Hl at="3" block class="prec-row"><code>*  /  //  %</code><span>곱셈, 나눗셈, 몫, 나머지</span></Hl>
<Hl at="4" block class="prec-row"><code>+  -</code><span>덧셈, 뺄셈</span></Hl>
</div>
<div class="figcap">[Python 산술 연산자의 우선순위. 위쪽이 높음]</div>
</HlGroup>

---
layout: exercise
kind: quiz
section: 1
handout: [0]
---

# 2 ** 3 ** 2의 값은?

- 거듭제곱이 두 번 이어질 때의 계산 방향은?

<Cover block>512. 오른쪽의 3 ** 2를 먼저 계산해 2 ** 9가 됨</Cover>

---
layout: lecture
section: 1
---

# 연산 순서—대화창에서 확인

<Repl name="prec_shell" />

---
layout: divider
section: 2
---

---
layout: lecture
section: 2
handout: last
---

# for 문의 구조

<CodeNotes name="for_basic" spaces="indent" :notes="[
  { term: '반복 변수', desc: '꺼낸 값을 하나씩 받는 변수', marks: [{ line: 1, find: 'i' }] },
  { term: '반복 범위', desc: '1부터 5까지의 정수', marks: [{ line: 1, find: 'range(1, 6)' }] },
  { term: '반복할 코드', desc: '콜론 뒤에 들여쓴 줄', marks: [{ line: 1, find: ':' }, { line: 2, find: 'print(i)' }] },
]" />

---
layout: lecture
section: 2
---

# for 문의 구조—문법

<SyntaxForm
  :width="560"
  :lines="['for {변수} in {반복 범위}:', '    {반복할 코드}']"
  :notes="[
    { slot: '변수', desc: '값을 하나씩 받는 이름' },
    { slot: '반복 범위', desc: 'range()나 리스트처럼 값을 차례로 내주는 대상' },
    { slot: '반복할 코드', desc: '들여쓴 줄 전체' },
  ]"
/>

---
layout: lecture
section: 2
id: range-table
---

# for 문의 구조—range() 함수

<Tbl mono="1" reveal caption="[range() 호출 형태와 만들어지는 값]">

| 호출 | 만들어지는 값 | 설명 |
|---|---|---|
| `range(5)` | 0, 1, 2, 3, 4 | 0부터 5 직전까지 |
| `range(1, 6)` | 1, 2, 3, 4, 5 | 시작 값 지정 |
| `range(0, 10, 2)` | 0, 2, 4, 6, 8 | 2씩 증가 |
| `range(5, 0, -1)` | <Cover>5, 4, 3, 2, 1</Cover> | 1씩 감소 |

</Tbl>

<Note kind="주의">끝 값은 포함되지 않음. range(1, 6)이 만드는 마지막 값은 5</Note>

---
layout: lecture
section: 2
---

# for 문의 구조—range() 살펴보기

<Repl name="range_shell" :width="920" />

---
layout: lecture
section: 2
---

# for 문의 구조—<Term en="loop">루프</Term> 제어변수

- 반복할 때마다 값이 바뀌는 변수
- <Term en="iteration">반복</Term> 한 번마다 range()가 만든 값을 차례로 받음

<Note kind="Tip">제어변수 이름은 i, j, k를 관례로 사용</Note>

<Note kind="잠깐">반복이 끝난 뒤에도 제어변수는 마지막 값을 가진 채 남음</Note>

---
layout: lecture
section: 2
---

# for 문의 구조—들여쓰기 오류

<ErrorCase name="indent_error" spaces="indent">

- `for` 문에 속한 줄은 <Sp :n="4" /> 들여쓰기
- 들여쓰지 않으면 실행 전에 오류로 중단

</ErrorCase>

---
layout: lecture
section: 2
---

# range()가 만드는 값 (#)

<SeqView range="5" />

<SeqView range="1, 6" />

---
layout: lecture
section: 2
---

# range()가 만드는 값 (#)

<SeqView range="0, 10, 2" />

<SeqView range="5, 0, -1" />

---
layout: lecture
section: 2
handout: [1, 2, 6, 7, 16, 17]
---

# for 문의 실행 과정

<TraceViewer name="loop_sum" />

---
layout: lecture
section: 2
---

# for 문의 실행 과정—while 문과 비교

<Compare :panes="[{ name: 'sum_for', label: 'for 문' }, { name: 'sum_while', label: 'while 문' }]" />

- 반복 횟수가 정해져 있으면 for 문, 조건으로 끝나면 while 문

---
layout: lecture
section: 2
---

# for 문의 실행 과정—입력값에 따른 결과

<Runs name="sum_to_n" dense />

---
layout: lecture
section: 2
---

# [실습] 짝수의 합 고쳐 보기

<RunCode name="loop_sum" spaces="indent" out-spaces />

<div class="run-side">

- 조건을 `i % 2 == 1`로 고치면?
- `range(1, 6)`을 `range(1, 11)`로 고치면?
- `print()`—쉼표로 나눈 값 사이에 <Sp /> 한 칸 출력

</div>

---
layout: lecture
section: 2
---

# [실습] 입력받은 수까지의 합

<RunCode name="sum_to_n" />

<div class="run-side">

- `input()`—입력한 값을 문자열로 돌려주는 함수
- 계산에 쓰려면 `int()`로 정수로 변환

</div>

---
layout: exercise
section: 2
---

# 구구단 한 단 출력

<div class="col-l">

- 단을 입력받아 1부터 9까지 곱한 결과를 한 줄에 하나씩 출력하시오.
- 출력 형식: `3 x 1 = 3`

<Note kind="Tip">곱하는 수는 range(1, 10)으로 생성</Note>

</div>

<div class="col-r">
<IoSample name="gugudan" :max="5" />
</div>

---
layout: exercise
kind: solution
section: 2
---

# 구구단 한 단 출력

- 입력받은 단을 정수로 바꾼 뒤 for 문으로 9번 반복

<RunCode name="gugudan" side />

---
layout: exercise
section: 2
---

# 1부터 n까지의 곱

- n을 입력받아 1부터 n까지 곱한 값을 출력하시오.

---
layout: divider
section: 3
---

---
layout: lecture
section: 3
---

# 함수 호출과 변수 범위—함수 정의 문법

<SyntaxForm
  :lines="['def {함수 이름}({매개변수}[, {매개변수}]):', '    {함수 본문}', '    [return {반환값}]']"
  :notes="[
    { slot: '함수 이름', desc: '호출할 때 쓰는 이름' },
    { slot: '매개변수', desc: '호출할 때 넘겨받는 값의 이름' },
    { slot: '함수 본문', desc: '호출될 때마다 실행되는 코드' },
    { slot: '반환값', desc: '호출한 곳으로 돌려주는 값' },
  ]"
/>

---
layout: lecture
section: 3
handout: [2, 3, 5, 6, 7]
---

# 함수 호출과 변수 범위

<HlGroup fill tone="dark">
<TraceViewer name="func_price" />
<Hl at="3" target="[data-line='3']" :pad="0" />
<Hl at="3" target="[data-frame='price']" />
<Hl at="5" target="[data-var='return']" :pad="2" />
</HlGroup>

---
layout: notice
---

# 과제 2 안내

- Exercise 2를 풀어 SnowBoard에 제출하시기 바랍니다.
- 마감은 ~3/28 23:59이며, 마감 후에는 제출할 수 없습니다.

제출 전에 다음 항목을 점검하여 주십시오.

- [ ] 파일 이름 `ex2.py`
- [ ] 실행 결과 캡쳐 1장 (n에 5를 입력)
- [ ] range()의 끝 값 복습 (<PageRef to="range-table" />쪽)

---
layout: closing
---

# Thank you

다음 시간: Week 05—함수

---
layout: lecture
---

# 연산자 우선순위—비교, 논리 연산자 포함

<Tbl mono="2">

| 순위 | 연산자 | 연산 |
|---|---|---|
| 1 | `( )` | 괄호 |
| 2 | `**` | 거듭제곱 |
| 3 | `*  /  //  %` | 곱셈, 나눗셈, 몫, 나머지 |
| 4 | `+  -` | 덧셈, 뺄셈 |
| 5 | `<  <=  >  >=  ==  !=` | 비교 |
| 6 | `not` | 논리 부정 |
| 7 | `and` | 논리곱 |
| 8 | `or` | 논리합 |

</Tbl>
