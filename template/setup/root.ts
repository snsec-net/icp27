import { slidesTitle, useNav } from '@slidev/client'
import { defineRootSetup } from '@slidev/types'
import { useHead } from '@unhead/vue'
import { computed } from 'vue'

/**
 * 브라우저 탭 제목에 지금 슬라이드의 제목을 앞에 붙인다: `for 문의 실행 과정 (2/3) - Week 04—반복문과 함수 - Slidev`.
 * Slidev는 탭에 덱 제목만 적는다. 슬라이드 제목은 (#) 번호가 채워진 것이다 (setup/preparser.ts).
 * 발표 화면과 발표자 화면에서만 붙이고, 표지와 제목이 없는 장, 내보내기 화면에서는 Slidev가 적는 덱 제목을 그대로 둔다.
 * 제목에 든 태그(`<Term en="loop">루프</Term>`)는 글자만 남긴다.
 */
export default defineRootSetup(() => {
  const { currentSlideRoute, isPlaying, isPresenter, isPrintMode } = useNav()
  const title = computed(() => {
    if (isPrintMode.value || !(isPlaying.value || isPresenter.value) || currentSlideRoute.value.no <= 1)
      return undefined
    const own = String(currentSlideRoute.value.meta?.slide?.title ?? '').replace(/<[^>]+>/g, '').trim()
    return own ? `${own} - ${slidesTitle}` : undefined
  })
  // Slidev가 뒤이어 등록하는 덱 제목보다 앞서도록 순위를 높인다.
  useHead({ title }, { tagPriority: 'high' })
})
