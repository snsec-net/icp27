---
theme: default
addons:
  - '@/../template'
title: Week 01—강의 소개와 첫 프로그램
canvasWidth: 1280
aspectRatio: 16/9
colorSchema: light
fonts:
  sans: Pretendard
  mono: JetBrains Mono
  provider: none
transition: none
sections:
  - title: 강의 소개
    items: [강의 목표, 주차별 강의 계획, 평가 방법, 과제와 자동 채점, 수업 진행 방식]
  - title: 첫 프로그램
    items:
      - 프로그램과 프로그래밍 언어
      - 실습 환경
      - 첫 프로그램
      - print() 함수
      - 오류 메시지
      - 주석
  - title: 계산
    items:
      - 산술 연산자
      - 연산 순서
      - "[실습] 거스름돈 계산"
  - title: 변수
    items:
      - 변수의 필요성
      - 변수 만들기
      - 변수 값 바꾸기
      - 변수 이름
      - "[실습] 변수로 고친 거스름돈 계산"
layout: cover-page
---

# Week 01—강의 소개와 첫 프로그램

---
layout: goals
---

# 학습 목표

- 강의의 목표, 일정, 평가 방법을 파악한다.
- Python 프로그램을 작성하고 실행해 본다.
- print() 함수로 글자와 계산 결과를 출력한다.
- 산술 연산자와 연산 순서를 익힌다.
- 변수를 만들고 값을 바꾸는 과정을 이해한다.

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
---

# 강의 목표

- Python으로 배우는 첫 프로그래밍
  - 수강 대상—프로그래밍 경험이 없는 입문자
- 15주 뒤에 할 수 있는 일
  - 반복문과 리스트로 많은 자료를 한 번에 처리
  - 함수로 큰 문제를 작은 문제로 나누어 해결
  - 파일에서 자료를 읽어 세고 계산
- 다른 교과목에서 프로그래밍을 도구로 쓰기 위한 준비

---
layout: lecture
section: 1
---

# 주차별 강의 계획

<Schedule
  :current="1"
  :weeks="[
    { n: 1, topic: '강의 소개와 첫 프로그램' },
    { n: 2, topic: '자료형과 입출력' },
    { n: 3, topic: '조건문' },
    { n: 4, topic: '반복문 (1)—for 문' },
    { n: 5, topic: '반복문 (2)—while 문' },
    { n: 6, topic: '리스트 (1)' },
    { n: 7, topic: '리스트 (2), 모의시험' },
    { n: 8, topic: '중간고사', note: '시험' },
    { n: 9, topic: '함수 (1)' },
    { n: 10, topic: '함수 (2), 모듈' },
    { n: 11, topic: '딕셔너리' },
    { n: 12, topic: '파일과 예외 처리' },
    { n: 13, topic: '클래스' },
    { n: 14, topic: '종합 실습, 모의시험' },
    { n: 15, topic: '기말고사', note: '시험' },
  ]"
/>

---
layout: lecture
section: 1
---

# 평가 방법

<Tbl :width="860">

| 항목 | 비율 | 내용 |
|---|---|---|
| 과제 | 50% | 11회. 7주차와 14주차는 과제 대신 모의시험 |
| 중간고사 | 20% | 8주차. 1~7주차 범위 |
| 기말고사 | 20% | 15주차. 9~13주차 범위 |
| 출결 | 10% | |

</Tbl>

<Note kind="주의">중간고사나 기말고사에 응시하지 않으면 F</Note>

---
layout: lecture
section: 1
---

# 과제와 자동 채점

<div class="col-l">

- 과제는 매주 제출
- 제출한 프로그램은 자동으로 채점
  - 프로그램을 실행하여 출력을 정답과 비교
  - 글자 하나, 띄어쓰기 하나까지 같아야 정답

</div>

<div class="col-r">
<div class="ios"><OutputBox text="합계: 7" label="정답" spaces /></div>
<div class="figcap">[정답 출력. <Sp />는 띄어쓰기 한 칸]</div>
<div class="ios" style="margin-top: 22px"><OutputBox text="합계:7" label="제출한 프로그램의 출력" spaces /></div>
<div class="figcap">[띄어쓰기가 빠져 오답으로 채점되는 출력]</div>
</div>

---
layout: lecture
section: 1
---

# 수업 진행 방식

- 주제마다 설명, 실습, 연습문제 순서로 진행
- 눈으로만 보지 말고 직접 실행할 것
  - 예제를 그대로 실행 → 한 군데 고쳐 다시 실행 → 예상한 결과와 비교
- 1~2주차 실습은 설치 없이 슬라이드의 실행 상자에서 진행
  - 개발 환경은 3주차 수업에서 함께 설치
- 질문은 SnowBoard Q&A 게시판이나 이메일로. 24시간 안에 답변

---
layout: divider
section: 2
---

---
layout: lecture
section: 2
---

# 프로그램과 프로그래밍 언어 (#)

- <Term en="program">프로그램</Term>—컴퓨터가 할 일을 순서대로 적은 글
- 컴퓨터는 적힌 순서대로, 적힌 그대로 실행
  - 빠진 단계를 스스로 채우지 않음
- <Term en="programming">프로그래밍</Term>—할 일을 빠짐없이, 순서에 맞게 적는 작업

---
layout: lecture
section: 2
---

# 프로그램과 프로그래밍 언어 (#)

- <Term en="programming language">프로그래밍 언어</Term>—컴퓨터에게 시킬 일을 적는 언어
  - <Term en="syntax">문법</Term>이 엄격함. 글자 하나만 틀려도 실행되지 않음
- Python <Term en="interpreter">인터프리터</Term>—<Term en="source code">소스코드</Term>를 위에서부터 한 줄씩 읽어 실행하는 프로그램

<Pipeline
  :stages="[
    { label: '소스코드', body: 'print(&quot;Hello, World!&quot;)', kind: 'code', sub: 'hello.py' },
    { label: 'Python 인터프리터', body: '한 줄씩 읽어 실행' },
    { label: '실행 결과', body: 'Hello, World!', kind: 'out' },
  ]"
  caption="[Python 프로그램이 실행되는 과정]"
/>

---
layout: lecture
section: 2
---

# 실습 환경

- 1~2주차 실습은 웹 브라우저로 강의 슬라이드를 열어 실행 상자에서 진행

<div style="padding: 22px 0 0 24px">
<Shot
  src="/runbox.png"
  :width="664"
  :marks="[
    { x: 77.96, y: 1.69, w: 10.04, h: 11.39, label: '편집—코드를 고칠 수 있는 상태로 전환' },
    { x: 88.91, y: 1.69, w: 10.04, h: 11.39, label: '실행—적힌 코드를 실행' },
    { x: 0, y: 47.68, w: 100, h: 52.32, label: '출력—실행한 결과' },
  ]"
/>
</div>

---
layout: lecture
section: 2
---

# 첫 프로그램—Hello, World!

<CodeNotes name="hello" :notes="[
  { term: '함수 이름', desc: 'print—화면에 출력하는 {함수|function}', marks: [{ line: 1, find: 'print' }] },
  { term: '괄호', desc: '출력할 값을 괄호 안에 적음', marks: [{ line: 1, find: '(' }, { line: 1, find: ')' }] },
  { term: '{문자열|string}', desc: '따옴표로 감싼 글자. 작은따옴표로 감싸도 같음', marks: [{ line: 1, find: '&quot;Hello, World!&quot;' }] },
]" />

---
layout: lecture
section: 2
---

# 첫 프로그램—실행해 보기

<RunCode name="hello" />

<div class="run-side">

- 실행 버튼을 눌러 출력 확인
- 편집 버튼을 누른 뒤 따옴표 안의 글자를 본인의 이름으로 고쳐 다시 실행
- 따옴표를 하나 지우고 실행하면?

</div>

---
layout: lecture
section: 2
handout: last
---

# 첫 프로그램—실행 순서

<TraceViewer name="ramen" no-vars :ask="[1]" />

<div v-click class="run-side">

- 위에서 아래로, 한 번에 한 줄씩 실행
- 줄의 순서를 바꾸면 출력의 순서도 바뀜

</div>

---
layout: lecture
section: 2
handout: last
---

# print() 함수—따옴표의 역할

<TraceViewer name="quote" no-vars ask out-spaces />

<div v-click class="run-side">

- 따옴표 안—적힌 글자 그대로 출력
- 따옴표 밖—계산한 값을 출력
- 쉼표로 나눈 값—<Sp /> 한 칸씩 띄어 차례로 출력

</div>

---
layout: exercise
kind: quiz
section: 2
handout: [0]
---

# print("7 * 6 =", 7 * 6)의 출력은?

- 따옴표 안과 밖을 나누어 생각할 것

<Cover block>7 * 6 = 42. 따옴표 안은 그대로 출력되고, 따옴표 밖의 7 * 6은 계산한 값 42로 출력됨</Cover>

---
layout: lecture
section: 2
---

# 오류 메시지—문법 오류

<ErrorCase name="err_quote">

- 닫는 따옴표가 빠진 코드
- 문법에 맞지 않으면 한 줄도 실행하지 않고 중단
- 오류 메시지는 마지막 줄부터 읽기
- `SyntaxError`—<Term en="syntax error">문법 오류</Term>

</ErrorCase>

---
layout: lecture
section: 2
---

# 오류 메시지—실행 중 오류

<ErrorCase name="err_name">

- `print`를 `prnt`로 잘못 적은 코드
- 1행은 실행되고 2행에서 중단
- `NameError`—Python이 모르는 이름을 썼을 때의 오류
- `line 2`—오류가 난 줄 번호

</ErrorCase>

---
layout: lecture
section: 2
---

# <Term en="comment">주석</Term>

<CodeNotes name="comment" :notes="[
  { term: '주석', desc: '#부터 줄 끝까지. 실행되지 않고, 코드를 읽는 사람을 위한 설명임', marks: [{ line: 1, find: '# 라면 2개를 끓일 때 필요한 물의 양 (mL)' }, { line: 2, find: '# 1개에 550 mL' }] },
  { term: '실행되는 코드', desc: '# 앞에 적은 코드는 그대로 실행', marks: [{ line: 2, find: 'print(550 * 2)' }] },
]" />

---
layout: exercise
section: 2
---

# 명함 출력

<div class="col-l">

- 본인의 이름, 학과, 이번 학기 목표를 한 줄에 하나씩 출력하시오.
- 출력 형식: `이름: 김눈송`

<Note kind="Tip">콜론 뒤에 <Sp /> 한 칸</Note>

</div>

<div class="col-r">
<IoSample name="ex_card" spaces />
</div>

---
layout: exercise
kind: solution
section: 2
---

# 명함 출력

- 줄마다 print() 함수를 한 번씩 <Term en="call">호출</Term>

<RunCode name="ex_card" side out-spaces />

---
layout: divider
section: 3
---

---
layout: lecture
section: 3
handout: last
---

# <Term en="arithmetic operator">산술 연산자</Term>—종류와 결과

<Tbl mono="1,3,4" :width="820" caption="[Python의 산술 연산자]">

| 연산자 | 연산 | 예 | 결과 |
|---|---|---|---|
| `+` | 덧셈 | `7 + 2` | `9` |
| `-` | 뺄셈 | `7 - 2` | `5` |
| `*` | 곱셈 | `7 * 2` | `14` |
| `/` | 나눗셈 | `7 / 2` | <Cover>`3.5`</Cover> |
| `//` | <Term en="floor division">몫</Term> | `7 // 2` | <Cover>`3`</Cover> |
| `%` | <Term en="modulo">나머지</Term> | `7 % 2` | <Cover>`1`</Cover> |
| `**` | <Term en="power">거듭제곱</Term> | `7 ** 2` | <Cover>`49`</Cover> |

</Tbl>

---
layout: lecture
section: 3
---

# 산술 연산자—몫과 나머지

<RunCode name="time" out-spaces />

<div class="run-side">

- 135분은 몇 시간 몇 분인가?
- `//`—나눗셈의 몫
- `%`—나눗셈의 나머지
- 135를 다른 값으로 고쳐 실행해 볼 것

</div>

---
layout: lecture
section: 3
handout: last
---

# 연산 순서—계산 과정

- <Term en="expression">표현식</Term>—계산하면 값 하나가 되는 코드
- 우선순위가 높은 연산부터, 순위가 같으면 왼쪽부터 계산

<ExprLadder name="precedence" caption="[(1 + 5) * 2 ** 3 - 10 // 4의 계산 순서]" />

---
layout: lecture
section: 3
handout: last
---

# 연산 순서—<Term en="operator precedence">연산자 우선순위</Term>

<HlGroup class="prec">
<div class="prec-expr"><Hl at="1">(1 + 5)</Hl><span>{{ ' ' }}</span><Hl at="3">*</Hl><span> 2 </span><Hl at="2">**</Hl><span> 3 </span><Hl at="4">-</Hl><span> 10 </span><Hl at="3">//</Hl><span> 4</span></div>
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
section: 3
handout: [0]
---

# 10 - 2 * 3 + 8 // 4의 값은?

- 먼저 계산할 연산 두 개는?

<Cover block>6. 2 * 3과 8 // 4를 먼저 계산한 뒤, 10 - 6 + 2를 왼쪽부터 계산</Cover>

---
layout: lecture
section: 3
---

# [실습] 거스름돈 계산

<RunCode name="change" />

<div class="run-side">

- 1,500원짜리 김밥 2줄과 1,800원짜리 라면 1개
- 1행—물건값의 합
- 2행—5,000원을 냈을 때의 거스름돈
- 김밥이 1,700원으로 오르면 고칠 곳은 몇 군데인가?

</div>

<Note kind="주의" :width="664">숫자에는 쉼표를 넣지 않음. 1,500이 아니라 1500</Note>

---
layout: divider
section: 4
---

---
layout: lecture
section: 4
---

# <Term en="variable">변수</Term>의 필요성

<Compare :panes="[{ name: 'change', label: '숫자를 그대로 적은 코드' }, { name: 'shop_var', label: '값에 이름을 붙인 코드' }]" output step />

- 값에 이름을 붙이면 숫자의 뜻이 드러나고, 고칠 곳이 한 군데로 줄어듦

---
layout: lecture
section: 4
---

# 변수 만들기—<Term en="assignment statement">할당문</Term>의 구조

<CodeNotes name="assign" :notes="[
  { term: '변수 이름', desc: '값에 붙이는 이름', marks: [{ line: 1, find: 'price' }] },
  { term: '{할당 연산자|assignment operator}', desc: '오른쪽 값을 왼쪽 이름에 저장. 같다는 뜻이 아님', marks: [{ line: 1, find: '=' }] },
  { term: '값', desc: '변수에 저장할 값', marks: [{ line: 1, find: '1500' }] },
  { term: '변수 사용', desc: '이름을 적은 자리는 저장된 값으로 바뀌어 계산에 쓰임', marks: [{ line: 2, find: 'price' }] },
]" />

---
layout: lecture
section: 4
handout: [1, 2, 3, 4]
---

# 변수 만들기—실행 과정

<TraceViewer name="vars" :ask="[1, 3]" out-spaces />

---
layout: lecture
section: 4
handout: [1, 2, 3, 4]
---

# 변수 값 바꾸기—실행 과정

<TraceViewer name="update" :ask="[2]" />

---
layout: lecture
section: 4
---

# 변수 값 바꾸기—할당문의 계산 순서

<CodeNotes name="update" :notes="[
  { term: '1. 오른쪽 표현식을 먼저 계산', desc: '지금 money의 값 5000에서 1500을 뺀 3500', marks: [{ line: 2, find: 'money - 1500' }] },
  { term: '2. 계산한 값을 저장', desc: 'money의 값이 3500으로 바뀜', marks: [{ line: 2, find: 'money =' }] },
]" />

---
layout: lecture
section: 4
handout: [2, 3, 4]
---

# 변수 값 바꾸기—다른 변수에 할당한 값

<TraceViewer name="copy" :ask="[3]" out-spaces />

---
layout: lecture
section: 4
---

# 변수 이름—규칙

<Tbl mono="1" :width="900">

| 이름 | 사용 | 까닭 |
|---|---|---|
| `price` | 가능 | 영문자로 시작 |
| `total_price2` | 가능 | 영문자, 숫자, 밑줄(_)로 구성 |
| `2price` | 불가능 | 숫자로 시작 |
| `total price` | 불가능 | 공백 포함 |
| `for` | 불가능 | Python이 미리 정해 둔 <Term en="keyword">키워드</Term> |

</Tbl>

<Note kind="주의">대문자와 소문자는 다른 글자. Price와 price는 서로 다른 변수</Note>

<Note kind="Tip">뜻이 드러나는 이름을 쓸 것. a보다 price</Note>

---
layout: lecture
section: 4
---

# 변수 이름—NameError

<ErrorCase name="err_var">

- `price`를 `pirce`로 잘못 적은 코드
- 만든 적 없는 이름을 쓰면 `NameError`
- `Did you mean: 'price'?`—Python이 추측한 이름

</ErrorCase>

---
layout: lecture
section: 4
---

# [실습] 변수로 고친 거스름돈 계산

<RunCode name="shop_var" />

<div class="run-side">

- 김밥 값을 1700으로 고쳐 실행. 고친 곳은 한 군데
- 낸 돈 5000에도 `paid`라는 이름을 붙여 볼 것

</div>

---
layout: exercise
section: 4
---

# 초를 시간, 분, 초로 바꾸기

<div class="col-l">

- 변수 `seconds`에 저장된 초를 시간, 분, 초로 나누어 출력하시오.
- `seconds`의 값을 바꾸어도 맞게 출력되어야 함

<Note kind="Tip">1시간은 3600초. 몫과 나머지를 사용</Note>

</div>

<div class="col-r">
<IoSample name="ex_time" spaces label="실행 예 (seconds = 3725)" />
</div>

---
layout: exercise
kind: solution
section: 4
---

# 초를 시간, 분, 초로 바꾸기

- 3600으로 나눈 몫이 시간, 3600으로 나눈 나머지를 60으로 나눈 몫이 분

<RunCode name="ex_time" dense out-spaces />

---
layout: exercise
section: 4
---

# 두 변수의 값 맞바꾸기

<RunCode name="ex_swap_q" />

<div class="run-side">

- 3행부터 코드를 넣어 `a`와 `b`의 값을 서로 바꾸시오.
- 출력이 `20 10`이 되어야 함
- `a = 20`처럼 숫자를 직접 적지 말 것

</div>

---
layout: exercise
kind: solution
section: 4
handout: [3, 4, 5, 6]
---

# 두 변수의 값 맞바꾸기

<TraceViewer name="ex_swap" :ask="[3, 4, 5]" out-spaces />

---
layout: closing
---

# Thank you

다음 시간: Week 02—자료형과 입출력

---
layout: lecture
---

# 용어 정리

<Glossary />
