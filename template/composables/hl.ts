import type { ComputedRef, InjectionKey } from 'vue'

/** HlGroup이 관리하는 하이라이트 하나 */
export interface HlItem {
  /** 감쌀 대상. 아직 화면에 없으면 null */
  el: () => HTMLElement | null
  on: ComputedRef<boolean>
  pad: number
}

export interface HlGroupApi {
  add: (item: HlItem) => void
  remove: (item: HlItem) => void
  root: () => HTMLElement | null
}

export const hlGroupKey: InjectionKey<HlGroupApi> = Symbol('hl-group')
