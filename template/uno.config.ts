import { defineConfig } from 'unocss'

export default defineConfig({
  // 슬라이싱 식 `[0:2]`, `[1:5]`를 UnoCSS가 CSS 속성(`[속성:값]`)으로 읽어 `0:2;` 같은 잘못된 규칙을 만든다.
  // 개발 서버와 PDF 내보내기는 그대로 돌지만 정적 빌드(slidev build)는 CSS를 줄이는 단계에서 멈춘다.
  // 숫자로 시작하는 속성 이름은 없으므로 그런 꼴은 모두 건너뛴다.
  blocklist: [/^\[-?\d[^\]]*\]$/],
})
