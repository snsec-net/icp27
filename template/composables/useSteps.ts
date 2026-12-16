import { useNav, useSlideContext } from '@slidev/client'
import { computed, onMounted, onUnmounted, ref } from 'vue'

let uid = 0

/**
 * 부품이 "상태 n개"를 슬라이드의 클릭 단계로 등록하고, 지금 몇 번째 상태인지 돌려준다.
 * 상태 0은 클릭 전, 상태 k는 k번 클릭한 뒤이다.
 */
export function useSteps(count: () => number, at: string | number = '+1') {
  const { $clicksContext: clicks } = useSlideContext()
  const id = `steps-${uid++}`
  const start = ref(1)

  onMounted(() => {
    const n = count()
    if (n < 2)
      return
    const info = clicks.calculateSince(at, n - 1)
    if (info) {
      start.value = info.start
      clicks.register(id, info)
    }
  })
  onUnmounted(() => clicks.unregister(id))

  return computed(() => Math.min(Math.max(clicks.current - start.value + 1, 0), count() - 1))
}

/** 두 박자로 나눌 상태: true이면 상태 1부터 모두, 배열이면 그 번호의 상태만 */
export type Ask = boolean | number[] | undefined

/**
 * 코드와 그림이 함께 움직이는 부품의 단계를 "지목 → 공개" 두 박자로 나눈다.
 *   지목(pending: true)   상태 k의 코드만 가리키고 그림은 상태 k - 1에 머문다. 여기서 결과를 묻는다.
 *   공개(pending: false)  그림이 상태 k로 바뀐다.
 * 두 박자로 나누지 않은 상태는 한 번 누를 때 코드와 그림이 같이 바뀐다.
 * 배포용 덱(머리말 handoutMode: true, tools/handout.mjs가 넣는다)에서는 나누지 않는다.
 * 따라서 슬라이드의 `handout: [..]`은 ask와 상관없이 늘 상태 번호이다.
 * `skip`은 두 박자로 나눌 수 없는 상태를 가린다 (예: 함수에서 돌아오는 단계).
 */
export function useAskSteps(count: () => number, ask: () => Ask, skip: (k: number) => boolean = () => false) {
  const { slides } = useNav()
  const frames = computed(() => {
    const handout = !!slides.value[0]?.meta?.slide?.frontmatter?.handoutMode
    const spec = handout ? false : ask()
    const list: { k: number, pending: boolean }[] = []
    for (let k = 0; k < count(); k++) {
      const on = spec === true || (Array.isArray(spec) && spec.includes(k))
      if (k > 0 && on && !skip(k))
        list.push({ k, pending: true })
      list.push({ k, pending: false })
    }
    return list
  })
  const at = useSteps(() => frames.value.length)
  return computed(() => frames.value[at.value])
}
